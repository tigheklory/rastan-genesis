// Export documentation-only C pseudocode and measured reports for the scripted
// (AI-free) Rastan decompile.
//
// Ported from the Baby Pac-Man DX ExportVidiot.java architecture (copied, not run from
// that repository): ParallelDecompiler, one .c file per function, functions.csv,
// xrefs.tsv, failures.tsv, spot checks and stats.json. Added for Rastan:
//   coverage.tsv          per-ROM-block instruction / data / unclassified byte totals
//   unclassified.tsv      every contiguous unclassified range with the evidence-based reason
//   indirect_flow.tsv     every computed jump/call and how many targets are known
// @category RastanScripted

import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import ghidra.app.decompiler.DecompileResults;
import ghidra.app.decompiler.DecompiledFunction;
import ghidra.app.decompiler.parallel.DecompilerCallback;
import ghidra.app.decompiler.parallel.ParallelDecompiler;
import ghidra.app.script.GhidraScript;
import ghidra.framework.Application;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressIterator;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.CodeUnitIterator;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceManager;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolTable;
import ghidra.util.task.TaskMonitor;

public class ExportRastanScripted extends GhidraScript {
    private record ExportResult(Function function, boolean success, boolean timedOut,
            String cText, String message) {}

    private String cpu;
    private int addressDigits;

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 6) {
            throw new IllegalArgumentException("ExportRastanScripted requires <cpu> <output-dir> " +
                "<analysis-timer-file> <mode> <workers> <spot-checks.tsv>");
        }
        cpu = args[0];
        addressDigits = currentProgram.getLanguage().getDefaultSpace().getSize() > 16 ? 6 : 4;
        Path output = Path.of(args[1]);
        Path functionsDirectory = output.resolve("functions");
        Files.createDirectories(functionsDirectory);
        deleteMatching(functionsDirectory, ".c");

        long analysisStarted = Long.parseLong(
            Files.readString(Path.of(args[2]), StandardCharsets.UTF_8).trim());
        double analysisSeconds = (System.nanoTime() - analysisStarted) / 1_000_000_000.0;
        long exportStarted = System.nanoTime();

        AddressSet rom = romSet();
        List<Function> functions = collectRomFunctions(rom);
        List<ExportResult> results = decompile(functions);
        results.sort(Comparator.comparing(result -> result.function().getEntryPoint()));

        Map<Address, ExportResult> resultsByEntry = new HashMap<>();
        for (ExportResult result : results) {
            resultsByEntry.put(result.function().getEntryPoint(), result);
            if (result.success()) {
                writeC(functionsDirectory, result);
            }
        }

        writeInventory(output.resolve("functions.csv"), results);
        writeFailures(output.resolve("failures.tsv"), results);
        writeCrossReferences(output.resolve("xrefs.tsv"), functions);
        writeSpotChecks(output.resolve("spot_checks.tsv"), Path.of(args[5]), resultsByEntry);
        writeBookmarks(output.resolve("bookmarks.tsv"));
        int indirect = writeIndirectFlow(output.resolve("indirect_flow.tsv"), rom);
        long[] coverage = writeCoverage(output.resolve("coverage.tsv"),
            output.resolve("unclassified.tsv"), output.resolve("code_ranges.tsv"));

        long successCount = results.stream().filter(ExportResult::success).count();
        long failureCount = results.size() - successCount;
        double exportSeconds = (System.nanoTime() - exportStarted) / 1_000_000_000.0;
        writeStats(output.resolve("stats.json"), args[3], Integer.parseInt(args[4]),
            functions.size(), successCount, failureCount, coverage, indirect, analysisSeconds,
            exportSeconds);

        println(String.format("RASTAN_SCRIPTED export %s: functions=%d success=%d failed=%d " +
            "code=%d data=%d unclassified=%d", cpu, functions.size(), successCount, failureCount,
            coverage[0], coverage[1], coverage[2]));
    }

    /** Every initialised, executable block (ROM, including Z80 bank overlays). */
    private AddressSet romSet() {
        AddressSet set = new AddressSet();
        for (MemoryBlock block : currentProgram.getMemory().getBlocks()) {
            if (block.isInitialized() && block.isExecute()) {
                set.addRange(block.getStart(), block.getEnd());
            }
        }
        return set;
    }

    private List<Function> collectRomFunctions(AddressSet rom) {
        List<Function> functions = new ArrayList<>();
        FunctionIterator iterator = currentProgram.getFunctionManager().getFunctions(true);
        while (iterator.hasNext()) {
            Function function = iterator.next();
            if (rom.contains(function.getEntryPoint())) {
                functions.add(function);
            }
        }
        // Overlay-space functions are not returned by the default iterator in every version.
        for (MemoryBlock block : currentProgram.getMemory().getBlocks()) {
            if (block.isOverlay() && block.isExecute()) {
                FunctionIterator overlay = currentProgram.getFunctionManager()
                    .getFunctions(new AddressSet(block.getStart(), block.getEnd()), true);
                while (overlay.hasNext()) {
                    Function function = overlay.next();
                    if (!functions.contains(function)) {
                        functions.add(function);
                    }
                }
            }
        }
        return functions;
    }

    private List<ExportResult> decompile(List<Function> functions) throws Exception {
        DecompilerCallback<ExportResult> callback = new DecompilerCallback<>(currentProgram,
            decompiler -> {
                decompiler.toggleCCode(true);
                decompiler.toggleSyntaxTree(true);
                decompiler.setSimplificationStyle("decompile");
            }) {
                @Override
                public ExportResult process(DecompileResults results, TaskMonitor taskMonitor) {
                    Function function = results.getFunction();
                    DecompiledFunction decompiled = results.getDecompiledFunction();
                    boolean success = results.decompileCompleted() && decompiled != null;
                    String cText = success ? decompiled.getC() : "";
                    String message = results.getErrorMessage();
                    return new ExportResult(function, success, results.isTimedOut(), cText,
                        message == null ? "" : message);
                }
            };
        callback.setTimeout(120);
        try {
            return ParallelDecompiler.decompileFunctions(callback, functions, monitor);
        }
        finally {
            callback.dispose();
        }
    }

    private String cFileName(Function function) {
        return address(function.getEntryPoint()).replace("::", "_") + "_" +
            safeName(function.getName()) + ".c";
    }

    private void writeC(Path directory, ExportResult result) throws Exception {
        Function function = result.function();
        String header = "/* Documentation-only Ghidra pseudocode (scripted, AI-free decompile).\n" +
            " * Original Rastan arcade " + cpu + " program, MAME set 'rastan' (World Rev 1).\n" +
            " * Not recompilable source; names and types are Ghidra's unless seeded.\n" +
            " * Function: " + function.getName() + " at " + address(function.getEntryPoint()) +
            "\n */\n\n";
        Files.writeString(directory.resolve(cFileName(function)), header + result.cText(),
            StandardCharsets.UTF_8);
    }

    private void writeInventory(Path path, List<ExportResult> results) throws Exception {
        Listing listing = currentProgram.getListing();
        Map<Address, Set<Address>> callers = new HashMap<>();
        Map<Address, Set<Address>> callees = new HashMap<>();
        for (ExportResult result : results) {
            Address source = result.function().getEntryPoint();
            InstructionIterator instructions =
                listing.getInstructions(result.function().getBody(), true);
            while (instructions.hasNext()) {
                for (Reference reference : instructions.next().getReferencesFrom()) {
                    if (!reference.getReferenceType().isCall()) {
                        continue;
                    }
                    Function target = getFunctionAt(reference.getToAddress());
                    if (target == null) {
                        continue;
                    }
                    callees.computeIfAbsent(source, k -> new HashSet<>()).add(target.getEntryPoint());
                    callers.computeIfAbsent(target.getEntryPoint(), k -> new HashSet<>()).add(source);
                }
            }
        }
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writer.write("entry,name,body_bytes,instruction_bytes,callers,callees,status,c_file,message,body_ranges\n");
            for (ExportResult result : results) {
                Function function = result.function();
                long instructionBytes = 0;
                InstructionIterator instructions = listing.getInstructions(function.getBody(), true);
                while (instructions.hasNext()) {
                    instructionBytes += instructions.next().getLength();
                }
                Address entry = function.getEntryPoint();
                writer.write(csv(address(entry)) + "," + csv(function.getName()) + "," +
                    function.getBody().getNumAddresses() + "," + instructionBytes + "," +
                    callers.getOrDefault(entry, Set.of()).size() + "," +
                    callees.getOrDefault(entry, Set.of()).size() + "," +
                    (result.success() ? "success" : "failed") + "," +
                    csv(result.success() ? "functions/" + cFileName(function) : "") + "," +
                    csv(result.message()) + "," + csv(ranges(function)) + "\n");
            }
        }
    }

    private String ranges(Function function) {
        List<String> parts = new ArrayList<>();
        for (var range : function.getBody().getAddressRanges()) {
            parts.add(address(range.getMinAddress()) + "-" + address(range.getMaxAddress()));
        }
        return String.join(";", parts);
    }

    private void writeFailures(Path path, List<ExportResult> results) throws Exception {
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writer.write("entry\tname\ttimed_out\tmessage\n");
            for (ExportResult result : results) {
                if (!result.success()) {
                    writer.write(address(result.function().getEntryPoint()) + "\t" +
                        tsv(result.function().getName()) + "\t" + result.timedOut() + "\t" +
                        tsv(result.message()) + "\n");
                }
            }
        }
    }

    private void writeCrossReferences(Path path, List<Function> functions) throws Exception {
        Listing listing = currentProgram.getListing();
        SymbolTable symbols = currentProgram.getSymbolTable();
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writer.write("source_function\tfrom\ttype\tto\ttarget_function\ttarget_symbol\n");
            for (Function function : functions) {
                InstructionIterator instructions = listing.getInstructions(function.getBody(), true);
                while (instructions.hasNext()) {
                    for (Reference reference : instructions.next().getReferencesFrom()) {
                        Function target = getFunctionContaining(reference.getToAddress());
                        Symbol symbol = symbols.getPrimarySymbol(reference.getToAddress());
                        writer.write(address(function.getEntryPoint()) + "\t" +
                            address(reference.getFromAddress()) + "\t" +
                            tsv(reference.getReferenceType().getName()) + "\t" +
                            address(reference.getToAddress()) + "\t" +
                            (target == null ? "" : address(target.getEntryPoint())) + "\t" +
                            (symbol == null ? "" : tsv(symbol.getName(true))) + "\n");
                    }
                }
            }
        }
    }

    private void writeSpotChecks(Path path, Path spotFile, Map<Address, ExportResult> results)
            throws Exception {
        Listing listing = currentProgram.getListing();
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8);
                BufferedReader reader = Files.newBufferedReader(spotFile, StandardCharsets.UTF_8)) {
            writer.write("address\tpurpose\tbytes\tinstruction\tcontaining_function\tfunction_name\tc_file\n");
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isBlank() || line.startsWith("#")) {
                    continue;
                }
                String[] fields = line.split("\t", -1);
                Address spot = toAddr(Long.parseLong(fields[0], 16));
                Instruction instruction = listing.getInstructionAt(spot);
                Function function = getFunctionContaining(spot);
                ExportResult result = function == null ? null : results.get(function.getEntryPoint());
                StringBuilder bytes = new StringBuilder();
                if (instruction != null) {
                    for (byte b : instruction.getBytes()) {
                        bytes.append(String.format("%02X", b & 0xff));
                    }
                }
                writer.write(address(spot) + "\t" + tsv(fields.length > 1 ? fields[1] : "") + "\t" +
                    bytes + "\t" + (instruction == null ? "MISSING" : tsv(instruction.toString())) +
                    "\t" + (function == null ? "" : address(function.getEntryPoint())) + "\t" +
                    (function == null ? "" : tsv(function.getName())) + "\t" +
                    (result != null && result.success() ? "functions/" + cFileName(function) : "") +
                    "\n");
            }
        }
    }

    /** Ghidra's Error/Warning bookmarks: disassembly conflicts and analyzer problems. */
    private void writeBookmarks(Path path) throws Exception {
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writer.write("address\ttype\tcategory\tcomment\n");
            for (String type : new String[] { "Error", "Warning" }) {
                var iterator = currentProgram.getBookmarkManager().getBookmarksIterator(type);
                while (iterator.hasNext()) {
                    var bookmark = iterator.next();
                    writer.write(address(bookmark.getAddress()) + "\t" + type + "\t" +
                        tsv(bookmark.getCategory()) + "\t" + tsv(bookmark.getComment()) + "\n");
                }
            }
        }
    }

    /** Computed jumps/calls and their known destinations; unresolved ones bound discovery. */
    private int writeIndirectFlow(Path path, AddressSet rom) throws Exception {
        Listing listing = currentProgram.getListing();
        int unresolved = 0;
        try (BufferedWriter writer = Files.newBufferedWriter(path, StandardCharsets.UTF_8)) {
            writer.write("address\tfunction\tinstruction\tflow\tknown_targets\tstatus\tcontext\n");
            InstructionIterator instructions = listing.getInstructions(rom, true);
            while (instructions.hasNext()) {
                Instruction instruction = instructions.next();
                if (!instruction.getFlowType().isComputed()) {
                    continue;
                }
                List<String> targets = new ArrayList<>();
                for (Reference reference : instruction.getReferencesFrom()) {
                    if (reference.getReferenceType().isFlow()) {
                        targets.add(address(reference.getToAddress()));
                    }
                }
                Function function = getFunctionContaining(instruction.getAddress());
                String status = targets.isEmpty() ? "unresolved" : "resolved";
                if (targets.isEmpty()) {
                    unresolved++;
                }
                writer.write(address(instruction.getAddress()) + "\t" +
                    (function == null ? "" : address(function.getEntryPoint())) + "\t" +
                    tsv(instruction.toString()) + "\t" + instruction.getFlowType().getName() + "\t" +
                    String.join(",", targets) + "\t" + status + "\t" + context(instruction) + "\n");
            }
        }
        return unresolved;
    }

    /** The 12 instructions before a computed-flow site: address|bytes|text, oldest first. */
    private String context(Instruction instruction) {
        List<String> items = new ArrayList<>();
        Instruction previous = instruction;
        for (int i = 0; i < 12; i++) {
            previous = currentProgram.getListing().getInstructionBefore(previous.getAddress());
            if (previous == null) {
                break;
            }
            StringBuilder bytes = new StringBuilder();
            try {
                for (byte b : previous.getBytes()) {
                    bytes.append(String.format("%02X", b & 0xff));
                }
            }
            catch (Exception e) {
                bytes.append("?");
            }
            items.add(0, address(previous.getAddress()) + "|" + bytes + "|" + tsv(previous.toString()));
        }
        return String.join(" ;; ", items);
    }

    /**
     * Classify every ROM byte as instruction, defined data or unclassified, per block,
     * and explain each contiguous unclassified range from the evidence in the database.
     */
    private long[] writeCoverage(Path coveragePath, Path unclassifiedPath, Path codePath)
            throws Exception {
        Listing listing = currentProgram.getListing();
        ReferenceManager references = currentProgram.getReferenceManager();
        long[] total = new long[3];
        try (BufferedWriter coverage = Files.newBufferedWriter(coveragePath, StandardCharsets.UTF_8);
                BufferedWriter gaps = Files.newBufferedWriter(unclassifiedPath,
                    StandardCharsets.UTF_8);
                BufferedWriter code = Files.newBufferedWriter(codePath, StandardCharsets.UTF_8)) {
            code.write("block\tstart\tend\tbytes\n");
            coverage.write("block\tstart\tend\tbytes\tinstruction_bytes\tdata_bytes\tunclassified_bytes\n");
            gaps.write("block\tstart\tend\tsize\tfill\treferences_in\treference_sources\treason\n");
            for (MemoryBlock block : currentProgram.getMemory().getBlocks()) {
                if (!block.isInitialized() || !block.isExecute()) {
                    continue;
                }
                long[] counts = new long[3];
                Address gapStart = null;
                Address gapEnd = null;
                Address runStart = null;
                Address runEnd = null;
                CodeUnitIterator units = listing.getCodeUnits(
                    new AddressSet(block.getStart(), block.getEnd()), true);
                while (units.hasNext()) {
                    CodeUnit unit = units.next();
                    long length = unit.getLength();
                    boolean undefined = false;
                    if (unit instanceof Instruction) {
                        counts[0] += length;
                        if (runStart == null) {
                            runStart = unit.getMinAddress();
                        }
                        runEnd = unit.getMaxAddress();
                    }
                    else if (unit instanceof Data data && data.isDefined()) {
                        counts[1] += length;
                    }
                    else {
                        counts[2] += length;
                        undefined = true;
                    }
                    if (!(unit instanceof Instruction) && runStart != null) {
                        code.write(block.getName() + "\t" + address(runStart) + "\t" +
                            address(runEnd) + "\t" + (runEnd.subtract(runStart) + 1) + "\n");
                        runStart = null;
                    }
                    if (undefined) {
                        if (gapStart == null) {
                            gapStart = unit.getMinAddress();
                        }
                        gapEnd = unit.getMaxAddress();
                    }
                    else if (gapStart != null) {
                        writeGap(gaps, block, gapStart, gapEnd, references);
                        gapStart = null;
                    }
                }
                if (gapStart != null) {
                    writeGap(gaps, block, gapStart, gapEnd, references);
                }
                if (runStart != null) {
                    code.write(block.getName() + "\t" + address(runStart) + "\t" +
                        address(runEnd) + "\t" + (runEnd.subtract(runStart) + 1) + "\n");
                }
                coverage.write(block.getName() + "\t" + address(block.getStart()) + "\t" +
                    address(block.getEnd()) + "\t" + block.getSize() + "\t" + counts[0] + "\t" +
                    counts[1] + "\t" + counts[2] + "\n");
                for (int i = 0; i < 3; i++) {
                    total[i] += counts[i];
                }
            }
        }
        return total;
    }

    private void writeGap(BufferedWriter writer, MemoryBlock block, Address start, Address end,
            ReferenceManager references) throws Exception {
        long size = end.subtract(start) + 1;
        byte[] bytes = new byte[(int) size];
        currentProgram.getMemory().getBytes(start, bytes);
        int ff = 0;
        int zero = 0;
        for (byte b : bytes) {
            ff += (b == (byte) 0xff) ? 1 : 0;
            zero += (b == 0) ? 1 : 0;
        }
        String fill = ff == size ? "all_FF" : zero == size ? "all_00" : "mixed";

        int count = 0;
        boolean fromCode = false;
        boolean flowRef = false;
        List<String> sources = new ArrayList<>();
        AddressIterator iterator = references.getReferenceDestinationIterator(
            new AddressSet(start, end), true);
        while (iterator.hasNext()) {
            Address destination = iterator.next();
            for (Reference reference : references.getReferencesTo(destination)) {
                count++;
                Instruction source = currentProgram.getListing()
                    .getInstructionAt(reference.getFromAddress());
                fromCode |= source != null;
                flowRef |= reference.getReferenceType().isFlow();
                if (sources.size() < 6) {
                    sources.add(address(reference.getFromAddress()) + ">" + address(destination) +
                        ":" + reference.getReferenceType().getName());
                }
            }
        }

        String reason;
        if (count == 0) {
            reason = fill.equals("all_FF") ? "erased EPROM fill 0xFF; no references found"
                : fill.equals("all_00") ? "zero fill; no references found"
                : block.isOverlay() ? "banked window: no static reference resolves into this bank"
                : "no references found from verified code, vectors or seeded tables";
        }
        else if (flowRef) {
            reason = "flow reference into range but Ghidra did not disassemble it (see sources)";
        }
        else if (fromCode) {
            reason = "referenced only as data by verified code; data type not yet defined";
        }
        else {
            reason = "referenced only from data (pointer/table), not from verified code";
        }
        writer.write(block.getName() + "\t" + address(start) + "\t" + address(end) + "\t" + size +
            "\t" + fill + "\t" + count + "\t" + String.join(" ", sources) + "\t" + reason + "\n");
    }

    private void writeStats(Path path, String mode, int workers, int discovered, long succeeded,
            long failed, long[] coverage, int unresolvedIndirect, double analysisSeconds,
            double exportSeconds) throws Exception {
        long romBytes = coverage[0] + coverage[1] + coverage[2];
        String json = "{\n" +
            "  \"cpu\": \"" + json(cpu) + "\",\n" +
            "  \"generated_at\": \"" + json(Instant.now().toString()) + "\",\n" +
            "  \"mode\": \"" + json(mode) + "\",\n" +
            "  \"ghidra_version\": \"" + json(Application.getApplicationVersion()) + "\",\n" +
            "  \"language\": \"" + json(currentProgram.getLanguageID().getIdAsString()) + "\",\n" +
            "  \"compiler_spec\": \"" +
                json(currentProgram.getCompilerSpec().getCompilerSpecID().getIdAsString()) + "\",\n" +
            "  \"input_sha256\": \"" + json(currentProgram.getExecutableSHA256()) + "\",\n" +
            "  \"workers\": " + workers + ",\n" +
            "  \"functions_discovered\": " + discovered + ",\n" +
            "  \"decompiled_successfully\": " + succeeded + ",\n" +
            "  \"decompilation_failures\": " + failed + ",\n" +
            "  \"rom_bytes\": " + romBytes + ",\n" +
            "  \"executable_bytes\": " + coverage[0] + ",\n" +
            "  \"data_bytes\": " + coverage[1] + ",\n" +
            "  \"unclassified_bytes\": " + coverage[2] + ",\n" +
            "  \"unresolved_indirect_flow\": " + unresolvedIndirect + ",\n" +
            String.format("  \"analysis_seconds\": %.6f,\n", analysisSeconds) +
            String.format("  \"export_seconds\": %.6f\n", exportSeconds) +
            "}\n";
        Files.writeString(path, json, StandardCharsets.UTF_8);
    }

    private void deleteMatching(Path directory, String suffix) throws Exception {
        try (var paths = Files.list(directory)) {
            for (Path path : paths.filter(p -> p.getFileName().toString().endsWith(suffix)).toList()) {
                Files.delete(path);
            }
        }
    }

    private String address(Address address) {
        String prefix = address.getAddressSpace().isOverlaySpace()
            ? address.getAddressSpace().getName() + "::" : "";
        return prefix + String.format("%0" + addressDigits + "X", address.getOffset());
    }

    private String safeName(String value) {
        return value.replaceAll("[^A-Za-z0-9_.-]", "_");
    }

    private String csv(String value) {
        return "\"" + value.replace("\"", "\"\"").replace("\r", " ").replace("\n", " ") + "\"";
    }

    private String tsv(String value) {
        return value.replace("\t", " ").replace("\r", " ").replace("\n", " ");
    }

    private String json(String value) {
        return value.replace("\\", "\\\\").replace("\"", "\\\"")
            .replace("\r", "\\r").replace("\n", "\\n");
    }
}
