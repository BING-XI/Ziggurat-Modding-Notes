"""The GhidraMCP HTTP API on 127.0.0.1:8089, served by headless pyghidra -- for Linux.

On Windows the Ghidra GUI ran the GhidraMCP 6.0.0 plugin, which served HTTP on port 8089.
`ghidra_annots.py`, `ghidra_fields.py` and `ghidra_types.py` talk to that API, and
`12-re-toolchain.md` quotes its raw endpoints for curl.  On Linux there is no plugin; this
server opens the Ghidra project headlessly through pyghidra and answers the same endpoints, so
those scripts and the curl lines work unchanged.

It holds the project open (Ghidra's project lock) until stopped, and saves the program after
every write, so stopping it loses nothing.  Stop it with Ctrl-C or SIGTERM; a SIGKILL leaves the
`.lock` file behind and the next open fails until it is deleted.

Run it with a Python that has pyghidra, with GHIDRA_INSTALL_DIR set:

    GHIDRA_INSTALL_DIR=<ghidra dir> <python with pyghidra> -B ghidra_shim.py --project <dir>/AoW1-vanilla.gpr

or set AOW_GHIDRA_PROJECT instead of --project.  ⚠ Point it at a COPY of the project: opening a
12.1.2 project in a newer Ghidra upgrades it one-way.

Endpoints (GET takes query parameters, POST a JSON body):
    GET  check_connection, get_metadata, list_open_programs
    GET  disassemble_function?address=      the function containing address, EOL comments after ';'
    GET  decompile_function_by_address?address=   (alias decompile_function)
    GET  get_xrefs_to?address=
    GET  search_functions?name_pattern=&limit=     case-insensitive substring; "name @ addr" lines
    GET  get_struct_layout?struct_name=
    GET  list_comments?contains=            shim only: JSON [{address, kind, comment}], PRE + EOL
    POST batch_set_comments  {decompiler_comments|disassembly_comments: [{address, comment}]}
                             decompiler = PRE comment, disassembly = EOL; "" clears
    POST create_enum         {name, size, values (JSON text or object)}   replaces an existing one
    POST create_struct       {name, fields (JSON text or list of {name,type,offset})}
                             refuses an existing name with "already exists"
    POST recreate_struct     same body; replaces in place, so pointers to it keep working
    POST set_parameter_type  {function_address, parameter_name, new_type}
"""
import argparse
import json
import os
import signal
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import pyghidra


def _addr(prog, text):
    text = str(text).strip()
    if text.lower().startswith("0x"):
        text = text[2:]
    a = prog.getAddressFactory().getAddress(text)
    if a is None:
        raise ValueError(f"bad address {text!r}")
    return a


class Ghidra:
    """One open program; every call runs on the server's single thread."""

    def __init__(self, gpr, program_path):
        from ghidra.app.decompiler import DecompInterface
        from ghidra.util.task import ConsoleTaskMonitor

        gpr = os.path.abspath(gpr)
        if not gpr.endswith(".gpr") or not os.path.isfile(gpr):
            sys.exit(f"not a Ghidra project file: {gpr}")
        self.project = pyghidra.open_project(os.path.dirname(gpr),
                                             os.path.basename(gpr)[:-4], create=False)
        if program_path is None:
            files = list(self.project.getProjectData().getRootFolder().getFiles())
            if len(files) != 1:
                names = [f.getPathname() for f in files]
                self.close()
                sys.exit(f"project holds {names}; pick one with --program")
            program_path = files[0].getPathname()
        self.prog, self.consumer = pyghidra.consume_program(self.project, program_path)
        self.monitor = ConsoleTaskMonitor()
        self.decomp = DecompInterface()
        self.decomp.openProgram(self.prog)

    def close(self):
        if getattr(self, "decomp", None) is not None:
            self.decomp.dispose()
            self.decomp = None
        if getattr(self, "prog", None) is not None:
            self.prog.release(self.consumer)
            self.prog = None
        if getattr(self, "project", None) is not None:
            self.project.close()
            self.project = None

    def write(self, what, fn):
        """Run fn inside a transaction, then save, so a stopped server has lost nothing."""
        with pyghidra.transaction(self.prog, what):
            result = fn()
        self.prog.save(what, self.monitor)
        self.decomp.flushCache()
        return result

    # ------------------------------------------------------------------ reads

    def check_connection(self, q):
        return f"Connected: GhidraMCP shim (pyghidra) running with program '{self.prog.getName()}'"

    def list_open_programs(self, q):
        return self.prog.getName()

    def get_metadata(self, q):
        p = self.prog
        return "\n".join([
            f"Program Name: {p.getName()}",
            f"Language: {p.getLanguageID()}",
            f"Compiler: {p.getCompilerSpec().getCompilerSpecID()}",
            f"Base Address: {p.getImageBase()}",
            f"Function Count: {p.getFunctionManager().getFunctionCount()}",
            f"Memory Size: {p.getMemory().getSize()} bytes",
        ])

    def _function(self, q):
        a = _addr(self.prog, q["address"])
        f = self.prog.getFunctionManager().getFunctionContaining(a)
        if f is None:
            raise ValueError(f"no function contains {a}")
        return f

    def disassemble_function(self, q):
        from ghidra.program.model.listing import CodeUnit
        f = self._function(q)
        listing = self.prog.getListing()
        out = []
        for ins in listing.getInstructions(f.getBody(), True):
            line = f"{ins.getAddress()}: {ins}"
            c = listing.getComment(CodeUnit.EOL_COMMENT, ins.getAddress())
            if c:
                line += f" ; {c}"
            out.append(line)
        return "\n".join(out)

    def decompile_function_by_address(self, q):
        f = self._function(q)
        r = self.decomp.decompileFunction(f, 120, self.monitor)
        if not r.decompileCompleted():
            raise ValueError(f"decompile failed: {r.getErrorMessage()}")
        return r.getDecompiledFunction().getC()

    decompile_function = decompile_function_by_address

    def get_xrefs_to(self, q):
        a = _addr(self.prog, q["address"])
        fm = self.prog.getFunctionManager()
        out = []
        for ref in self.prog.getReferenceManager().getReferencesTo(a):
            src = ref.getFromAddress()
            f = fm.getFunctionContaining(src)
            out.append(f"From {src} in {f.getName() if f else '-'} [{ref.getReferenceType()}]")
        return "\n".join(out) or "no references"

    def search_functions(self, q):
        needle = q.get("name_pattern", "").lower()
        limit = int(q.get("limit", 100))
        offset = int(q.get("offset", 0))
        hits = [f"{f.getName()} @ {f.getEntryPoint()}"
                for f in self.prog.getFunctionManager().getFunctions(True)
                if needle in f.getName().lower()]
        return "\n".join(hits[offset:offset + limit])

    def list_comments(self, q):
        """PRE and EOL comments containing `contains` (shim only; not a GhidraMCP endpoint)."""
        from ghidra.program.model.listing import CodeUnit
        needle = q.get("contains", "")
        listing, mem = self.prog.getListing(), self.prog.getMemory()
        out = []
        for kind, label in ((CodeUnit.PRE_COMMENT, "pre"), (CodeUnit.EOL_COMMENT, "eol")):
            for a in listing.getCommentAddressIterator(kind, mem, True):
                c = listing.getComment(kind, a)
                if c and needle in c:
                    out.append({"address": str(a), "kind": label, "comment": c})
        return out

    def get_struct_layout(self, q):
        name = q["struct_name"]
        st = self.prog.getDataTypeManager().getDataType(f"/{name}")
        if st is None:
            raise ValueError(f"no data type /{name}")
        out = [f"Structure: {st.getPathName()}", f"Size: {st.getLength()} bytes",
               "Offset | Size | Type | Name"]
        for c in st.getDefinedComponents():
            out.append(f"0x{c.getOffset():04X} | {c.getLength()} | "
                       f"{c.getDataType().getDisplayName()} | {c.getFieldName()}")
        return "\n".join(out)

    # ------------------------------------------------------------------ writes

    def batch_set_comments(self, body):
        from ghidra.program.model.listing import CodeUnit
        listing = self.prog.getListing()
        kinds = (("decompiler_comments", CodeUnit.PRE_COMMENT),
                 ("disassembly_comments", CodeUnit.EOL_COMMENT))

        def run():
            counts = {}
            for key, kind in kinds:
                n = 0
                for item in body.get(key) or []:
                    text = item.get("comment") or None      # "" clears
                    listing.setComment(_addr(self.prog, item["address"]), kind, text)
                    n += 1
                counts[f"{key}_set"] = n
            return counts

        return {"success": True, **self.write("batch_set_comments", run)}

    def _parse_type(self, text):
        from ghidra.util.data import DataTypeParser
        from ghidra.util.data.DataTypeParser import AllowedDataTypes
        dtm = self.prog.getDataTypeManager()
        return DataTypeParser(dtm, dtm, None, AllowedDataTypes.ALL).parse(str(text).strip())

    def create_enum(self, body):
        from ghidra.program.model.data import (CategoryPath, DataTypeConflictHandler,
                                               EnumDataType)
        values = body["values"]
        if isinstance(values, str):
            values = json.loads(values)
        en = EnumDataType(CategoryPath.ROOT, body["name"], int(body.get("size", 4)))
        for k, v in sorted(values.items(), key=lambda kv: int(kv[1])):
            en.add(k, int(v))
        dtm = self.prog.getDataTypeManager()
        existed = dtm.getDataType(f"/{body['name']}") is not None
        self.write(f"create_enum {body['name']}", lambda: dtm.addDataType(
            en, DataTypeConflictHandler.REPLACE_HANDLER))
        return {"status": "success",
                "message": f"{'replaced' if existed else 'created'} enum {body['name']} "
                           f"({len(values)} values)"}

    def _struct(self, body, replace):
        from ghidra.program.model.data import (CategoryPath, DataTypeConflictHandler,
                                               PointerDataType, StructureDataType)
        name = body["name"]
        dtm = self.prog.getDataTypeManager()
        if not replace and dtm.getDataType(f"/{name}") is not None:
            return {"status": "error", "message": f"Structure {name} already exists"}
        fields = body["fields"]
        if isinstance(fields, str):
            fields = json.loads(fields)
        warnings, typed = [], []
        for f in fields:
            try:
                dt = self._parse_type(f["type"])
            except Exception as e:                 # e.g. a pointer to a class not made yet
                if not str(f["type"]).rstrip().endswith("*"):
                    raise ValueError(f"field {f['name']}: type {f['type']!r}: {e}")
                dt = PointerDataType(None, dtm)
                warnings.append(f"{f['name']}: {f['type']} unknown, typed void *")
            typed.append((int(f["offset"]), dt, f["name"]))
        size = max((off + dt.getLength() for off, dt, _ in typed), default=0)
        st = StructureDataType(CategoryPath.ROOT, name, size, dtm)
        for off, dt, fname in sorted(typed, key=lambda t: t[0]):
            st.replaceAtOffset(off, dt, dt.getLength(), fname, None)
        self.write(f"{'recreate' if replace else 'create'}_struct {name}", lambda: dtm.addDataType(
            st, DataTypeConflictHandler.REPLACE_HANDLER))
        return {"status": "success", "message": f"struct {name}: {len(typed)} fields, {size} bytes",
                "warnings": warnings}

    def create_struct(self, body):
        return self._struct(body, replace=False)

    def recreate_struct(self, body):
        return self._struct(body, replace=True)

    def set_parameter_type(self, body):
        from ghidra.program.model.symbol import SourceType
        f = self._function({"address": body["function_address"]})
        dt = self._parse_type(body["new_type"])
        params = [p for p in f.getParameters() if p.getName() == body["parameter_name"]]
        if not params:
            return {"status": "error",
                    "message": f"{f.getName()} has no parameter {body['parameter_name']}"}
        self.write(f"set_parameter_type {f.getName()}",
                   lambda: params[0].setDataType(dt, SourceType.USER_DEFINED))
        return {"status": "success", "message": f"{f.getName()}.{body['parameter_name']}: {dt}"}


GETS = {"check_connection", "get_metadata", "list_open_programs", "disassemble_function",
        "decompile_function_by_address", "decompile_function", "get_xrefs_to",
        "search_functions", "get_struct_layout", "list_comments"}
POSTS = {"batch_set_comments", "create_enum", "create_struct", "recreate_struct",
         "set_parameter_type"}


def make_handler(g):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code, payload):
            if isinstance(payload, (dict, list)):
                data, ctype = json.dumps(payload).encode(), "application/json"
            else:
                data, ctype = str(payload).encode("utf8"), "text/plain; charset=utf-8"
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _dispatch(self, allowed, arg):
            name = urlparse(self.path).path.strip("/")
            if name not in allowed:
                self._reply(404, {"status": "error", "message": f"unknown endpoint {name!r}"})
                return
            try:
                self._reply(200, getattr(g, name)(arg))
            except ConnectionError:       # the client gave up (e.g. polled while the JVM started)
                pass
            except Exception as e:
                self._reply(500, {"status": "error", "message": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            self._dispatch(GETS, q)

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError as e:
                self._reply(400, {"status": "error", "message": f"bad JSON: {e}"})
                return
            self._dispatch(POSTS, body)

        def log_message(self, fmt, *args):
            sys.stderr.write("%s\n" % (fmt % args))

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", default=os.environ.get("AOW_GHIDRA_PROJECT"),
                    help="the .gpr file (default: $AOW_GHIDRA_PROJECT)")
    ap.add_argument("--program", help="project path of the program, e.g. /AoWEPACK_vanilla.dpl "
                                      "(default: the project's only program)")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8089)
    args = ap.parse_args()
    if not args.project:
        ap.error("give --project or set AOW_GHIDRA_PROJECT")
    if not os.environ.get("GHIDRA_INSTALL_DIR"):
        ap.error("set GHIDRA_INSTALL_DIR to the Ghidra install folder")

    server = HTTPServer((args.host, args.port), None)   # bind first: fail before the JVM starts
    pyghidra.start()
    g = Ghidra(args.project, args.program)
    server.RequestHandlerClass = make_handler(g)

    def stop(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    print(f"serving {g.prog.getName()} on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        g.close()
        print("closed the project", flush=True)


if __name__ == "__main__":
    main()
