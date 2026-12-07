# Krikzz Mega EverDrive PRO SSF-FS contingency reference

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0272

## Provenance and local archive

Krikzz published SSF-FS on December 4, 2026 at 2:46 p.m. EST in commit `006cca4527abd9219bfd42e8d1b70cba775901e9`. The archive pins `80708bec1c89813458ec02b6b364363addb8269d` from 3:05 p.m. EST that day, including the follow-up library README and Extended-SSF specification. No separate library version appears in the release. The announcement URL is retained as provenance. GitHub's commit records establish the dates and contents. [Announcement](https://x.com/krikzz/status/2128942082643358077) · [Introduction commit](https://github.com/krikzz/mega-ed-pub/commit/006cca4527abd9219bfd42e8d1b70cba775901e9) · [Pinned upstream tree](https://github.com/krikzz/mega-ed-pub/tree/80708bec1c89813458ec02b6b364363addb8269d)

The manifest lists **26 unmodified files totaling 219,113 bytes**, including the complete `ssf-fs/` release subtree, the root README and ignore rules, Extended-SSF specification, MIT license, and USB launcher dependencies. Upstream uses `.md` for Mega Drive binaries. `ssf-fs/ssf-fs.md` is the bundled 32 KiB demo ROM, and `ssf-fs/test-rom/ssf-fs-exp.7z` contains Krikzz's 256 MiB expanded test image. The short demo identifies itself as `SSF-FS SAMPLE`. A streamed comparison verified the expanded image contains that demo in bank 0, followed by exactly 511 synthetic numbered banks as specified by the expansion script. The archive contains these upstream examples in their original distribution form.

- Originals: `third_party/krikzz/mega_everdrive_pro/ssf-fs/originals/`
- Inventory, pinned URLs, byte lengths, SHA-256, Git blob IDs: [manifest.json](../../third_party/krikzz/mega_everdrive_pro/ssf-fs/manifest.json)
- Upstream MIT grant: `third_party/krikzz/mega_everdrive_pro/ssf-fs/originals/LICENSE`. Include its copyright and permission notice when redistributing the software or substantial portions. The whole local snapshot is ignored so the reference and manifest can travel independently of the upstream files. The older firmware and title-specific IPS retain their separate archival treatment.

### Reproduce or verify

From the project root, use `verify` to check a local copy or change the first argument to `fetch` to retrieve missing files from their immutable URLs. The fetch path needs network access to `raw.githubusercontent.com`. Both modes check the complete file set and validate every file against both digests. The local archive was fetched as GitHub Contents API base64 at the same pinned commit and verified against its Git blob IDs before placement. The bundled 7-Zip archive also passed `7z t`.

```bash
python3 - verify <<'PY'
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

archive = Path('third_party/krikzz/mega_everdrive_pro/ssf-fs')
manifest = json.loads((archive / 'manifest.json').read_text())
originals = archive / manifest['local_root']
mode, = sys.argv[1:]
if mode not in ('verify', 'fetch'):
    raise SystemExit('expected verify or fetch')

for entry in manifest['files']:
    path = originals / entry['path']
    missing = not path.is_file()
    if missing and mode == 'fetch':
        with urlopen(entry['url'], timeout=60) as response:
            data = response.read()
    else:
        data = path.read_bytes()
    git_header = f'blob {len(data)}\0'.encode()
    if (len(data) != entry['size_bytes']
        or hashlib.sha256(data).hexdigest() != entry['sha256']
        or hashlib.sha1(git_header + data).hexdigest() != entry['git_blob_sha1']):
        raise SystemExit(f'archive mismatch: {path}')
    if missing:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
expected = {entry['path'] for entry in manifest['files']}
actual = {p.relative_to(originals).as_posix() for p in originals.rglob('*') if p.is_file()}
if actual != expected:
    raise SystemExit(f'file set mismatch: {sorted(actual ^ expected)}')
print(f'Verified {len(actual)} files')
PY
```

## Hardware, firmware and address space

SSF-FS layers on-demand file loading over the SSF mapper. The console sees eight **512 KiB** cartridge windows, totaling **4 MiB (32 Mibit)** at Genesis CPU addresses `$000000–$3FFFFF`. Slot `s` starts at `s * $80000`. The Extended-SSF mapper uses write-only 16-bit control registers at Genesis hardware addresses `$A130F0 + 2*s`. Low five bits select one of 32 physical banks. CTRL0 also controls write protection, the LED and `#CART`; writes to CTRL0 require bit 15 set. Conventional SSF2 uses the odd byte ports and keeps slot 0 fixed. SSF-FS uses a word store so the low byte also reaches the standard register lane on compatible implementations. Keep the vector/code window pinned in practice. The pinned code masks `slot` to three bits, does not reject slot 0, and writes the bare bank value, which lacks the Extended-SSF CTRL0 unlock. [Extended-SSF specification](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/extended-ssf.md) · [Pinned library](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/ssf-fs.c#L230-L238)

| Capacity | Meaning |
| --- | --- |
| 16 MiB / 128 Mibit | Extended-SSF physical bank address space. PRO has two 8 MiB PSRAM regions. |
| 8 MiB / 64 Mibit | Logical banks 0–15 stay preloaded in PRO PSRAM0. They still need to be mapped into a CPU window to be read. |
| 7 MiB / 56 Mibit | Physical banks 16–29 in PSRAM1 form a 14-bank cache. Bank 30 is outside the cache. Bank 31 is designated backup RAM. |
| 4 GiB logical byte span | Source arithmetic ceiling. The 16-bit API parameter can express more bank numbers than the 32-bit `bank * $80000` file seek. Bank 8,191 starts at `$FFF80000` and bank 8,192 aliases offset zero. Neither the firmware's maximum file size nor a successful 4 GiB launch is established. The implementation reads a whole bank on a miss, so use complete banks and stay within the actual file and device limits. |

The FS path requires Mega EverDrive **PRO** and successful read-only opening of the executing ROM's microSD path. `ed_is_present` first checks the PRO/CORE register signature, then requires PRO device ID `$18` from `CMD_STATUS2`. A source comment dates that command to the `v24.xxxx` family without establishing a complete minimum firmware version. **Use v26.1202 or later for oversized launches**. Krikzz's changelog identifies v26.1202 as the first version that attempts to launch images exceeding onboard memory, and the Neverhood release names it explicitly. The SSF-FS README gives no separate minimum for the full API or smaller development images. CORE has no PSRAM1 and falls back to the standard mapper path. Ordinary fixed-mapper cartridges cannot run a build that depends on these mappings. Emulator fallback needs compatible SSF switching and sufficient ROM loader capacity, with no PRO SD streaming in that mode. No specific emulator release, add-on configuration or console revision was run in this task. [Krikzz firmware changelog](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/changelog.txt) · [SSF-FS compatibility](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/README.md#compatibility)

Genesis Plus GX source recognizes the `SEGA SSF` header and maps 512 KiB pages into its loaded ROM, with source addresses masked to its ROM allocation. Its separate conventional SSF2 mapper keeps slot 0 fixed. This establishes a bank-switching path in that source. It supplies no evidence that a particular emulator version can load Krikzz’s 256 MiB sample or preserve SRAM with its sample header. [Genesis Plus GX cartridge source](https://github.com/ekeeke/Genesis-Plus-GX/blob/master/core/cart_hw/md_cart.c)

## File loading, cache and error behavior

1. The library queries the cartridge for the current ROM path using `CMD_ROM_PATH` (`$31`) and opens it with `CMD_F_FOPN` (`$C9`, `FA_READ`). A failed file open yields standard mapper mode. A failed path-query status itself is ignored by the library.
2. A request in FS mode for bank 16 or above looks up its logical bank in the cache. On a miss, it refreshes timestamps for every currently mapped cache bank, selects the lowest remaining timestamp and updates the cache bookkeeping. Empty entries start at timestamp zero. The implementation renormalizes 32-bit timestamps when the tick wraps.
3. `CMD_F_FPTR` (`$CF`) seeks to the logical bank offset. `CMD_F_FRD_MEM` (`$CB`) transfers `$80000` bytes to `physical_bank * $80000` in the cartridge FCI address space. The four command bytes are `+`, its complement, the command, and its complement. The byte FIFO data register is at Genesis hardware `$A130D1`, and FIFO status is at `$A130D2`. A zero FIFO byte starts the cartridge transfer. The host polls completion status, then writes the chosen physical bank to the window register. No 512 KiB Genesis RAM buffer is used.
4. The lower-level file functions return cartridge status bytes. `ssf_set_bank` returns `void`, updates cache metadata before I/O and ignores seek/read errors. The code does not validate ROM bounds or short reads and has polling with no timeout. A failed load can install stale or incomplete data as a cache hit. Treat missing or invalid SD data and concurrent cartridge I/O as unqualified behavior. [Cartridge I/O source](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/everdrive.c) · [Cache source](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/ssf-fs.c#L88-L176)

## Public API and lifecycle

| Function | Arguments and result |
| --- | --- |
| `ROM_mode ssf_init(u8 cache_reset)` | Call once at game startup. Probes backup RAM and ROM modes, opens the ROM in FS mode, and sets identity mappings and cache metadata. Pass `1` for safe empty-cache initialization. Pass `0` only with known preloaded PSRAM1 banks from a cold launch and before any bank switching. Returns `ROM_MODE_FS` or `ROM_MODE_STD`. |
| `ROM_mode ssf_get_mode()` | Returns the ROM mode selected at initialization. |
| `void ssf_set_bank(u8 slot, u16 bank)` | Maps a **logical ROM bank** to a window. A new request for the same slot replaces that mapping. The previous cached bank can be evicted once no window maps it. |
| `void ssf_bram_read(u8 *dst, u32 len)` | Reads `len` logical bytes starting at backup-RAM offset zero into `dst`. |
| `void ssf_bram_write(u8 *src, u32 len)` | Writes `len` logical bytes starting at backup-RAM offset zero from `src`. Neither backup function checks buffer length, cartridge capacity or persistence. |

There is no public shutdown, unmap, flush or close call. Backup mode is detected separately by changing, reading back and restoring the word at Genesis CPU address `$000110` with Extended-SSF write enable. In Extended-SSF backup mode it temporarily maps bank 31 into slot 4, toggles write protection and restores the previous mapping. In standard backup mode bit 0 of `$A130F1` selects SRAM at CPU address `$200000`. Both paths copy a logical byte per 16-bit address step using the low byte. The caller must keep slot 4 free from concurrent use during backup access. Use normal startup initialization on a reset/relaunch that returns through boot, with `cache_reset=1` unless the cold-start conditions are known. The sample does not establish persistence across reset, menu return or power-off. [Public declarations](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/ssf-fs.h) · [Initialization and BRAM code](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/ssf-fs.c)

A C example for native 68000 code follows. Assume the image contains a complete bank 40 and that the call, its code and dependencies are in a permanently mapped bank. In an application with a separately verified conventional mapper that can map bank 40, the same bank request can also use `ROM_MODE_STD`. This example exits early in that mode because it has no such compatibility assumption.

```c
#include "everdrive.h"
#include "ssf-fs.h"

/* Call once from startup. Slot 7 is available exclusively to this example. */
int read_asset_word(u16 *result)
{
    if (ssf_init(1) != ROM_MODE_FS) {
        return 0;
    }

    ssf_set_bank(7, 40); /* ROM file offset 0x01400000. */
    const volatile u16 *window = (const volatile u16 *)(7UL * SSF_BANK_SIZE);
    *result = window[0x20 / 2];
    ssf_set_bank(7, 7); /* Replace the mapping once all readers are done. */
    return 1;          /* FS mode was selected. The API supplies no read status. */
}
```

## Toolchain, timing and integration constraints

The standalone sample includes its own startup, linker script and test program. Its Makefile points at a Windows-style m68k GCC 3.4.6 installation, compiles for `-m68000` with absolute hardware accesses and GNU99, links bare metal against `libgcc.a`, and uses `objcopy` to produce the padded sample image. The public library is `ssf-fs.c/.h` plus `everdrive.c/.h` and the `sys.h` type definitions. The sample additionally needs `sega.s`, `rom.ld`, `main.c`, `sys.c/.h`, `str.c/.h` and `font.bin`. The optional host scripts need Python 3, and USB launch uses the bundled `edlink.exe` via Mono on Linux/macOS. Launching through USB does not establish that the running image has a valid microSD path for FS mode. The sample header contains `SEGA SSF` at ROM file offset `$100`, the Extended-SSF activation string. The SSF-FS sources define no separate mapper ID, firmware tag or required enlarged header-size field. Preserve the destination platform's own checksum, ROM-bound and backup-RAM header requirements if evaluating a future target. [Sample Makefile](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/Makefile) · [Sample startup and header](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/sega.s)

The two library C files compiled to **2,066 bytes of `.text`** (1,030 mapper and 1,036 cartridge I/O) and **112 bytes of `.bss`** with the project's `m68k-elf-gcc` 14.2.0 using `-std=gnu99 -m68000 -Wall -O2 -fomit-frame-pointer -fstack-usage -c`. The compiler reports a 1,048-byte frame for `ssf_get_map_mode` including its 1,025-byte path buffer, before deeper calls. It also warns about the intentional absolute-address `$000110` read/write probe. These are object measurements and exclude application code, final linking, library helpers pulled in at link time and total call-chain stack usage. No runnable image was generated.

Krikzz estimates about **100 ms** per cache miss. PSRAM1 cannot be read by the 68000 during the transfer, even through another window. The bank loader, its call chain, vectors, interrupt code and data read by interrupts must remain accessible in PSRAM0 or RAM while a miss is in progress. The library supplies no interrupt masking, bus arbitration or synchronization for shared cache state, the file cursor, or the FIFO. Treat it as non-reentrant and keep cartridge requests out of VBlank/IRQ paths. VDP DMA from a remapped window must finish before that window changes, and DMA must not read PSRAM1 while it is inaccessible. The same residency concern applies to the Z80 when it reads cartridge audio. The sample's cartridge DMA-start FIFO write is distinct from a Genesis VDP DMA operation and supplies no Z80 bus request or VDP-idle wait. Timing and bus interactions on hardware remain untested. [Upstream timing and placement limits](https://github.com/krikzz/mega-ed-pub/blob/80708bec1c89813458ec02b6b364363addb8269d/ssf-fs/README.md#limitations)

## Relationship to the Neverhood IPS

SSF-FS generalizes the earlier 68000-to-cartridge bank loader for software that integrates its API. The 0247 IPS's code at patched Genesis ROM offset `$044F4E` sends seek `$CF`, computes the logical offset, then sends read-to-memory `$CB` with the physical destination and `$80000` length. Its write at ROM offset `$044F8C` kicks the same FIFO at hardware address `$A130D1` with zero. Both use first-bank residency, a 14-bank cache and bank 31 for saves. This comparison comes from the archived IPS payload and the pinned C source. It does not establish identical internal firmware behavior for other commands.

The IPS is a title-specific binary patch with its own reset and TRAP #15 dispatch, bank checks, and VDP-idle/Z80 coordination at patched Genesis ROM offsets `$044F9E–$044FE4`. The reusable C API leaves those calling and bus policies to the integrating program. It does not replace the IPS for an existing Neverhood ROM. The patch bounds logical banks to 0–167 (84 MiB / 672 Mibit). The library has no such title-specific guard, and its actual upper bound is qualified above. The v26.1202 oversize-launch requirement remains relevant. The source provides no version gate that establishes broader firmware compatibility. [0247 release reference](krikzz_mega_everdrive_pro_expanded_rom_support.md) · [Krikzz Neverhood release](https://krikzz.com/forum/index.php?topic=14378.0#msg97410)

## Contingency implications for Rastan

An optional target, if separately authorized, would need native integration. The current linker places boot at Genesis ROM offset `$000000`, the wrapper at `$070000`, and cartridge-readable Z80 audio on `$8000` boundaries. That layout and the postpatcher use direct cartridge pointers. The canonical verifier enforces a 4 MiB linear ROM and checks the ROM-end field at file offset `$1A4`. A flashcart menu setting alone cannot change those pointer lifetimes or verifier contracts. [Current linker](../../apps/rastan-direct/link.ld) · [Canonical verifier](../../tools/translation/verify_canonical_rom.py)

Possible assets for later banking include large graphics payloads and audio data with bounded lifetimes. Offline-generated bank-and-offset descriptors could retain deduplicated assets and expose their bank dependencies at scene and checkpoint entry. A future review would need to prove which windows keep translated code, vectors, interrupt paths and cartridge audio readers accessible, where safe prefetch can avoid visible SD stalls, and how consumers keep mappings through DMA completion or the last Z80 read. Checkpoint entry would have to establish the assets it needs directly. The two hardware-only C objects compiled with the existing non-SGDK compiler. Full linking, bank-aware reflow/relocation, header correctness, mapper-aware gates and emulator plus PRO validation remain outside this reference. Additional cartridge storage leaves Genesis VRAM, CRAM and work RAM limits unchanged.

## Project scope and verification

Phase 0 classification is **INFRASTRUCTURE**. No known finding, high rediscovery hazard or deferred candidate applies. No strong or confirmed contradiction was identified. OPEN-017 is physical-hardware context only, with no new evidence or closure. Branch `rastan-direct-proposal`, HEAD `7240851f`, counter **585**. Build 0585 is the latest numbered evidence-backed candidate and the R3-S1 development checkpoint is 0270. This archive supplies no new build acceptance. There is no semantic cut, retired chip tail, runtime compatibility layer or change in arcade execution, VBlank or native VDP/SAT ownership.

Verification covered upstream file identity, local SHA-256, the demo archive's internal integrity, the header and library object compilation. It did not include a firmware install, sample launch, physical Genesis or emulator execution. Outstanding hardware questions include actual file-size limits, supported file systems and device revisions, SD latency under load, DMA/Z80 interactions and save persistence. All production work, the 0247 archive, the existing 4 MiB target and the build counter were preserved. No push.

**NEXT ACTION** — Retain the archive for future use if Rastan needs expanded cartridge storage. No production action is required.
