// Seed the scripted (AI-free) Rastan decompile: memory map, volatile I/O, vectors,
// verified labels and evidence-backed code-pointer / jump tables.
//
// Ported from the Baby Pac-Man DX SeedVidiot.java architecture (copied, not run from
// that repository). Everything is driven by the authored TSV files in
// analysis/decomp_scripted/ so the same script serves the 68000 and the Z80.
//
// Idempotent: never renames a user-defined symbol, never overwrites a non-empty
// plate comment, never deletes a function, and fails loudly when ROM bytes differ
// from a seed's expectation.
// @category RastanScripted

import java.io.BufferedReader;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import ghidra.app.cmd.disassemble.DisassembleCommand;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.address.AddressSet;
import ghidra.program.model.address.AddressSpace;
import ghidra.program.model.data.DataType;
import ghidra.program.model.data.Pointer16DataType;
import ghidra.program.model.data.Pointer32DataType;
import ghidra.program.model.data.WordDataType;
import ghidra.program.model.listing.CommentType;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.RefType;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolTable;

public class SeedRastanScripted extends GhidraScript {
    private String cpu;
    private Path seedDir;
    private Path imageDir;
    private boolean bigEndian;
    private final List<String> report = new ArrayList<>();

    @Override
    protected void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 5) {
            throw new IllegalArgumentException(
                "SeedRastanScripted requires <cpu> <language> <seed-dir> <image-dir> <timer-file>");
        }
        cpu = args[0];
        String language = currentProgram.getLanguageID().getIdAsString();
        if (!args[1].equals(language)) {
            throw new IllegalStateException("wrong processor language: " + language +
                " (expected " + args[1] + ")");
        }
        seedDir = Path.of(args[2]);
        imageDir = Path.of(args[3]);
        bigEndian = currentProgram.getLanguage().isBigEndian();

        applyAnalysisOptions();
        seedMemoryMap();
        seedRegisterValues();
        seedVectors();
        seedLabels();
        seedTables();

        Path timer = Path.of(args[4]);
        Files.createDirectories(timer.getParent());
        Files.writeString(timer, Long.toString(System.nanoTime()), StandardCharsets.UTF_8);
        Files.write(timer.resolveSibling(cpu + "-seed-report.txt"), report, StandardCharsets.UTF_8);
        println("RASTAN_SCRIPTED seed complete for " + cpu + " (" + report.size() + " actions)");
    }

    // ------------------------------------------------------------------ analysis options

    private void applyAnalysisOptions() throws Exception {
        java.util.Map<String, String> current = getCurrentAnalysisOptionsAndValues(currentProgram);
        for (String[] all : readRowsFrom(seedDir.resolve("analysis_options.tsv"), 4)) {
            if (!"all".equals(all[0]) && !cpu.equals(all[0])) {
                continue;
            }
            String[] row = { all[1], all[2], all[3] };
            if (!current.containsKey(row[0])) {
                report.add("analysis-option-absent\t" + row[0]);
                continue;
            }
            if (!row[1].equals(current.get(row[0]))) {
                setAnalysisOption(currentProgram, row[0], row[1]);
                report.add("analysis-option\t" + row[0] + "=" + row[1]);
            }
        }
    }

    // ------------------------------------------------------------------ memory map

    private void seedMemoryMap() throws Exception {
        Memory memory = currentProgram.getMemory();
        for (String[] row : readRows(cpu + "_memory_map.tsv", 7)) {
            String name = row[0];
            long start = hex(row[1]);
            long length = hex(row[2]);
            String kind = row[3];
            String perms = row[4];
            boolean isVolatile = "yes".equals(row[5]);
            MemoryBlock block = memory.getBlock(name);

            if ("rom".equals(kind)) {
                block = romBlock(name, start, length);
            }
            else if ("uninit".equals(kind)) {
                if (block == null) {
                    block = memory.getBlock(toAddr(start));
                    if (block != null) {
                        throw new IllegalStateException(String.format(
                            "%s at 0x%X overlaps existing block %s", name, start, block.getName()));
                    }
                    block = memory.createUninitializedBlock(name, toAddr(start), length, false);
                    report.add("block-created\t" + name);
                }
            }
            else if (kind.startsWith("overlay:")) {
                if (block == null) {
                    Path file = imageDir.resolve(kind.substring("overlay:".length()));
                    byte[] bytes = Files.readAllBytes(file);
                    if (bytes.length != length) {
                        throw new IllegalStateException(name + ": overlay file size " + bytes.length);
                    }
                    try (InputStream in = Files.newInputStream(file)) {
                        block = memory.createInitializedBlock(name, toAddr(start), in, length,
                            monitor, true);
                    }
                    report.add("overlay-created\t" + name);
                }
            }
            else {
                throw new IllegalArgumentException("unknown memory kind " + kind);
            }
            if (block.getStart().getOffset() != start || block.getSize() != length) {
                throw new IllegalStateException(String.format(
                    "block %s is 0x%X+0x%X, expected 0x%X+0x%X; use a new project name",
                    name, block.getStart().getOffset(), block.getSize(), start, length));
            }
            block.setRead(perms.contains("r"));
            block.setWrite(perms.contains("w"));
            block.setExecute(perms.contains("x"));
            block.setVolatile(isVolatile);
            block.setSourceName("seed: " + row[6]);
        }
    }

    /** The imported ROM image may need splitting (Z80 fixed ROM + bank window). */
    private MemoryBlock romBlock(String name, long start, long length) throws Exception {
        Memory memory = currentProgram.getMemory();
        MemoryBlock byName = memory.getBlock(name);
        if (byName != null) {
            return byName;
        }
        MemoryBlock block = memory.getBlock(toAddr(start));
        if (block == null || !block.isInitialized() || block.isOverlay()) {
            throw new IllegalStateException(String.format(
                "no imported ROM bytes at 0x%X for %s", start, name));
        }
        if (block.getStart().getOffset() != start) {
            memory.split(block, toAddr(start));
            block = memory.getBlock(toAddr(start));
        }
        if (block.getSize() > length) {
            memory.split(block, toAddr(start + length));
            block = memory.getBlock(toAddr(start));
        }
        block.setName(name);
        report.add("rom-block\t" + name);
        return block;
    }

    // ------------------------------------------------------------------ register context

    private void seedRegisterValues() throws Exception {
        var context = currentProgram.getProgramContext();
        for (String[] row : readRows(cpu + "_register_values.tsv", 5)) {
            var register = currentProgram.getRegister(row[0]);
            if (register == null) {
                throw new IllegalArgumentException("unknown register " + row[0]);
            }
            java.math.BigInteger value = new java.math.BigInteger(row[1], 16);
            Address start = toAddr(hex(row[2]));
            Address end = toAddr(hex(row[3]));
            java.math.BigInteger existing = context.getValue(register, start, false);
            if (!value.equals(existing)) {
                context.setValue(register, start, end, value);
                report.add("register-value\t" + row[0] + "=" + row[1] + "\t" + row[2] + "-" + row[3]);
            }
        }
    }

    // ------------------------------------------------------------------ vectors

    private void seedVectors() throws Exception {
        Listing listing = currentProgram.getListing();
        for (String[] row : readRows(cpu + "_vectors.tsv", 5)) {
            Address address = toAddr(hex(row[0]));
            String kind = row[1];
            if ("fixed".equals(kind)) {
                checkBytes(address, row[3], row[2]);
                entry(address, null);
                comment(address, CommentType.PRE, "vector: " + row[2] + " - " + row[4]);
                continue;
            }
            long expected = hex(row[3]);
            long actual = getInt(address) & 0xffffffffL;
            if (actual != expected) {
                throw new IllegalStateException(String.format(
                    "vector %s at %s: expected %08X, found %08X", row[2], address, expected, actual));
            }
            Data data = listing.getDefinedDataAt(address);
            if (data == null) {
                data = createData(address, new Pointer32DataType());
            }
            comment(address, CommentType.EOL, row[2] + ": " + row[4]);
            if ("code".equals(kind)) {
                Address target = toAddr(expected);
                if (!hasReference(data, target)) {
                    createMemoryReference(data, target, RefType.DATA);
                }
                entry(target, null);
            }
            else if (!"data".equals(kind)) {
                throw new IllegalArgumentException("unknown vector kind " + kind);
            }
        }
    }

    // ------------------------------------------------------------------ labels

    private void seedLabels() throws Exception {
        for (String[] row : readRows(cpu + "_labels.tsv", 4)) {
            Address address = toAddr(hex(row[0]));
            if ("function".equals(row[1])) {
                entry(address, row[2]);
            }
            else if (!"label".equals(row[1])) {
                throw new IllegalArgumentException("unknown label kind " + row[1]);
            }
            label(address, row[2]);
            comment(address, CommentType.PLATE, row[3]);
        }
    }

    // ------------------------------------------------------------------ tables

    /**
     * Columns: address kind count base from targets evidence.
     * ptr32/ptr16: table of absolute code pointers; each target becomes a function.
     * rel16: signed words added to base; targets are jump destinations of the
     *        computed JMP at <from> and receive COMPUTED_JUMP references from it.
     * abs16: absolute 16-bit words (CPU byte order) read by the computed jump at <from>.
     * jump:  explicit computed-jump destinations for the instruction at <from>
     *        (no table in ROM); targets are listed directly.
     */
    private void seedTables() throws Exception {
        for (String[] row : readRows(cpu + "_tables.tsv", 7)) {
            Address table = toAddr(hex(row[0]));
            String kind = row[1];
            int count = Integer.parseInt(row[2]);
            String[] listed = row[5].split(",");
            if (listed.length != count) {
                throw new IllegalStateException(row[0] + ": count " + count +
                    " but " + listed.length + " targets listed");
            }
            List<Address> targets = new ArrayList<>();
            for (int i = 0; i < count; i++) {
                long expected = hex(listed[i].trim());
                long actual;
                if ("ptr32".equals(kind)) {
                    actual = getInt(table.add(4L * i)) & 0xffffffffL;
                }
                else if ("ptr16".equals(kind)) {
                    actual = word(table.add(2L * i));
                }
                else if ("rel16".equals(kind)) {
                    actual = (hex(row[3]) + (short) word(table.add(2L * i))) & 0xffffffffL;
                }
                else if ("abs16".equals(kind)) {
                    actual = word(table.add(2L * i));
                }
                else if ("jump".equals(kind)) {
                    actual = expected;
                }
                else {
                    throw new IllegalArgumentException("unknown table kind " + kind);
                }
                if (actual != expected) {
                    throw new IllegalStateException(String.format(
                        "table %s entry %d: expected %X, decoded %X", row[0], i, expected, actual));
                }
                targets.add(toAddr(expected));
            }

            if ("ptr32".equals(kind) || "ptr16".equals(kind)) {
                int size = "ptr32".equals(kind) ? 4 : 2;
                for (int i = 0; i < count; i++) {
                    Address slot = table.add((long) size * i);
                    Data data = defineIfFree(slot, "ptr32".equals(kind)
                        ? new Pointer32DataType() : new Pointer16DataType());
                    if (data != null && !hasReference(data, targets.get(i))) {
                        createMemoryReference(data, targets.get(i), RefType.DATA);
                    }
                    entry(targets.get(i), null);
                }
                if (!row[4].isBlank()) {
                    Address callAddress = toAddr(hex(row[4]));
                    if (currentProgram.getListing().getInstructionAt(callAddress) == null) {
                        disassemble(callAddress);
                    }
                    Instruction call = currentProgram.getListing().getInstructionAt(callAddress);
                    if (call == null || !call.getFlowType().isComputed()) {
                        throw new IllegalStateException(row[0] + ": no computed call at " + row[4]);
                    }
                    for (Address target : targets) {
                        boolean present = false;
                        for (Reference ref : call.getReferencesFrom()) {
                            present |= ref.getToAddress().equals(target);
                        }
                        if (!present) {
                            call.addMnemonicReference(target, RefType.COMPUTED_CALL,
                                SourceType.USER_DEFINED);
                        }
                    }
                }
            }
            else {
                if ("rel16".equals(kind)) {
                    for (int i = 0; i < count; i++) {
                        defineIfFree(table.add(2L * i), new WordDataType());
                    }
                }
                else if ("abs16".equals(kind)) {
                    for (int i = 0; i < count; i++) {
                        Data data = defineIfFree(table.add(2L * i), new Pointer16DataType());
                        if (data != null && !hasReference(data, targets.get(i))) {
                            createMemoryReference(data, targets.get(i), RefType.DATA);
                        }
                    }
                }
                Address from = toAddr(hex(row[4]));
                Instruction jump = currentProgram.getListing().getInstructionAt(from);
                if (jump == null) {
                    disassemble(from);
                    jump = currentProgram.getListing().getInstructionAt(from);
                }
                if (jump == null || !jump.getFlowType().isComputed()) {
                    throw new IllegalStateException(row[0] + ": no computed-flow instruction at " +
                        row[4]);
                }
                Address nullTarget = "rel16".equals(kind) ? toAddr(hex(row[3])) : null;
                for (Address target : targets) {
                    if (target.equals(nullTarget)) {
                        continue;   // offset-0 slot: unused case, no destination
                    }
                    boolean present = false;
                    for (Reference ref : jump.getReferencesFrom()) {
                        present |= ref.getToAddress().equals(target);
                    }
                    if (!present) {
                        jump.addMnemonicReference(target, RefType.COMPUTED_JUMP,
                            SourceType.USER_DEFINED);
                    }
                    disassemble(target);
                }
            }
            comment(table, CommentType.PLATE, "evidence table (" + kind + ", " + count +
                " entries): " + row[6]);
            report.add("table\t" + row[0] + "\t" + kind + "\t" + count);
        }
    }

    // ------------------------------------------------------------------ helpers

    private void entry(Address address, String name) throws Exception {
        addEntryPoint(address);
        if (currentProgram.getListing().getInstructionAt(address) == null) {
            DisassembleCommand cmd = new DisassembleCommand(address, null, true);
            cmd.applyTo(currentProgram, monitor);
        }
        Function function = getFunctionAt(address);
        if (function == null) {
            function = createFunction(address, null);
            if (function == null) {
                throw new IllegalStateException("could not create function at " + address);
            }
            report.add("function-created\t" + address);
        }
        if (name != null && function.getSymbol().getSource() != SourceType.USER_DEFINED) {
            function.setName(name, SourceType.USER_DEFINED);
        }
    }

    private void label(Address address, String name) throws Exception {
        SymbolTable symbols = currentProgram.getSymbolTable();
        for (Symbol symbol : symbols.getSymbols(address)) {
            if (symbol.getName().equals(name)) {
                return;
            }
        }
        Symbol primary = symbols.getPrimarySymbol(address);
        boolean makePrimary = primary == null || primary.isDynamic() ||
            primary.getSource() != SourceType.USER_DEFINED;
        createLabel(address, name, makePrimary, SourceType.USER_DEFINED);
    }

    private void comment(Address address, CommentType type, String text) {
        Listing listing = currentProgram.getListing();
        String existing = listing.getComment(type, address);
        if (existing == null || existing.isBlank()) {
            listing.setComment(address, type, text);
        }
    }

    private Data defineIfFree(Address address, DataType type) throws Exception {
        Listing listing = currentProgram.getListing();
        Data data = listing.getDefinedDataAt(address);
        if (data != null) {
            return data;
        }
        for (int i = 0; i < type.getLength(); i++) {
            Instruction overlap = listing.getInstructionContaining(address.add(i));
            if (overlap == null) {
                continue;
            }
            // A byte-verified table slot outranks a speculative decode of the same bytes,
            // but never silently: function entries are refused, every clear is reported.
            if (getFunctionAt(overlap.getAddress()) != null) {
                throw new IllegalStateException("verified table slot " + address +
                    " overlaps function entry " + overlap.getAddress());
            }
            report.add("cleared-instruction\t" + overlap.getAddress() + "\t" + overlap +
                "\toverlaps verified table slot " + address);
            listing.clearCodeUnits(overlap.getAddress(), overlap.getMaxAddress(), false);
        }
        return createData(address, type);
    }

    private boolean hasReference(Data data, Address target) {
        for (Reference ref : data.getReferencesFrom()) {
            if (ref.getToAddress().equals(target)) {
                return true;
            }
        }
        return false;
    }

    private void checkBytes(Address address, String expectHex, String name) throws Exception {
        for (int i = 0; i < expectHex.length() / 2; i++) {
            int expected = Integer.parseInt(expectHex.substring(2 * i, 2 * i + 2), 16);
            int actual = getByte(address.add(i)) & 0xff;
            if (actual != expected) {
                throw new IllegalStateException(String.format(
                    "%s at %s+%d: expected %02X, found %02X", name, address, i, expected, actual));
            }
        }
    }

    private long word(Address address) throws Exception {
        int a = getByte(address) & 0xff;
        int b = getByte(address.add(1)) & 0xff;
        return bigEndian ? (a << 8) | b : (b << 8) | a;
    }

    private List<String[]> readRows(String file, int columns) throws Exception {
        return readRowsFrom(seedDir.resolve(file), columns);
    }

    private List<String[]> readRowsFrom(Path path, int columns) throws Exception {
        String file = path.getFileName().toString();
        List<String[]> rows = new ArrayList<>();
        try (BufferedReader reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
            String line;
            while ((line = reader.readLine()) != null) {
                if (line.isBlank() || line.startsWith("#")) {
                    continue;
                }
                String[] fields = line.split("\t", -1);
                if (fields.length != columns) {
                    throw new IllegalArgumentException(file + ": expected " + columns +
                        " columns: " + line);
                }
                rows.add(fields);
            }
        }
        return rows;
    }

    private static long hex(String value) {
        return Long.parseLong(value.trim(), 16);
    }
}
