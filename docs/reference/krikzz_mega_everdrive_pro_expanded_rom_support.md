# Krikzz Mega EverDrive PRO expanded ROM support

TIGHE-USE-ONLY-INCREMENTAL-NO-REUSED-UNIQUE-PROMT-ID-0247

Archived December 3, 2026. This is a contingency reference for Rastan Genesis. The normal build continues to target the ordinary 4 MiB linear cartridge format. Tighe purchased a Mega EverDrive PRO on Black Friday 2026.

## Release and capacity

Krikzz published two complementary pieces. Mega EverDrive PRO firmware **v26.1202 or later** lets the menu attempt to launch images beyond the former **15 MB** limit (Krikzz's notation). The **Neverhood-specific IPS** adds the native code that fetches banks from microSD during gameplay. Its required source image has CRC32 **`1520627B`**. The IPS has no separate version number in the announcement, archive or readme. The firmware version encodes a December 2, 2026 build date. The vendor index and forum snapshot show its public availability on December 3, 2026. The ZIP member timestamps are December 2 and carry no timezone. [Krikzz announcement](https://krikzz.com/forum/index.php?topic=14378.0#msg97410) · [Krikzz firmware index](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/) · [Krikzz changelog](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/changelog.txt)

| Quantity | Confirmed value and scope |
| --- | --- |
| Rastan's current linear cartridge cap | 4 MiB = 32 Mib = 4,194,304 bytes. |
| PRO onboard memory | The manual lists 16 MB PSRAM and 1 MB SRAM. The published Extended-SSF layout selects 32 physical banks of 512 KiB, totaling 16 MiB = 128 Mib, with bank 31 designated for backup RAM. |
| Neverhood patch's logical bank range | The IPS rejects bank requests at or above 168. At 512 KiB per bank, that range spans 84 MiB = 672 Mib = 88,080,384 bytes. This is the title-specific bound, also consistent with the reported image size. |
| General maximum for PRO streaming | Unspecified by Krikzz in the release. The loader change and the title-specific bound establish no general maximum or guarantee that arbitrary large images will run. |

A MiB is 1,048,576 bytes and a Mib is 1,048,576 bits. The PRO cartridge supplies the storage and bank controller on stock Genesis or Mega Drive hardware. The console still sees the same 4 MiB cartridge aperture. The release names the PRO only and gives no qualification matrix for console revisions, clones, other EverDrive models or attached add-ons. Use the console region appropriate to the ROM. The manual documents general regional and expansion limitations. [PRO manual, pp. 2 and 13](https://krikzz.com/pub/support/mega-everdrive/pro-series/mega-ed-pro-manual.pdf) · [Extended-SSF specification](https://krikzz.com/pub/support/mega-everdrive/pro-series/extended-ssf.txt)

## Local archive

Original files are under `third_party/krikzz/mega_everdrive_pro/originals/`. The ZIP and EFU are byte-for-byte downloads. The two ZIP members are byte-for-byte extractions. The forum snapshot uses a local filename for the unmodified HTTP response body. FileKiwi is the delivery service linked by the Krikzz announcement. Its retention period makes the local ZIP the durable copy.

| File in archive | Original source | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| `NeverHood MEGA-PRO.zip` | [Krikzz-linked FileKiwi download](https://file.kiwi/a030d2ad#MWjm6l-jBr07j2aDHbD7xw) | 1,631 | `ba5d5795c651da5bcc606db8ea29fb91376de66695508b6e26ec2513c3e75f97` |
| `NeverHood, The.ips` | ZIP member | 1,674 | `2c0b8e6ba6476dc59b52ad778444e8e2453f908381068d10cae2ce752ef3716b` |
| `readme.txt` | ZIP member | 357 | `ce2aec5ef3f141fbf5cdabf154a734b7a4caaaa274abbbfcb85df289b7b253f8` |
| `mega-pro-fw-v26.1202.efu` | [Krikzz firmware](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/mega-pro-fw-v26.1202.efu) | 3,383,632 | `d8b2741d6c5d915a42f9e4121c14681a820e661042de8dba4998591431b9366e` |
| `changelog.txt` | [Krikzz firmware changelog](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/changelog.txt) | 14,735 | `1609382a262354b168117a066ddd0fd2ac0f939bfc23d9a23d32c5c9264b7084` |
| `efu-install.txt` | [Krikzz installation note](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/efu-install.txt) | 556 | `d36cc0b005808f5760de83466d85f5674d2e925a4b2225c6166f9cf525d338ef` |
| `extended-ssf.txt` | [Krikzz mapper description](https://krikzz.com/pub/support/mega-everdrive/pro-series/extended-ssf.txt) | 1,143 | `63e7fb29793e0e06beb28a70617160e954885c28e987656310518b09ef5b4e0b` |
| `mega-ed-pro-manual.pdf` | [Krikzz PRO manual, June 23, 2026](https://krikzz.com/pub/support/mega-everdrive/pro-series/mega-ed-pro-manual.pdf) | 513,381 | `c0fc2133cb2258ab80838e7668ef973bdfda3295d4d1196c8e4242bb0ba8704c` |
| `topic-14378.0.html` | [Original Krikzz forum topic](https://krikzz.com/forum/index.php?topic=14378.0) | 25,952 | `312176214cf5bdd8f422bea3c8401fcf5c6d78c2e65fb4a3e0605100777f5c7f` |

The release post, ZIP readme and vendor download listings provide no explicit redistribution grant for these files. The directory's `.gitignore` keeps `originals/` local. A Git clone will contain the reference and ignore rule. Back up the originals separately if moving workstations. The public Mega EverDrive development sources are a separate distribution. [Krikzz development sources](https://github.com/krikzz/mega-ed-pub)

## Install, launch and remove the Neverhood patch

1. On the PRO, check **Main Menu → Device Info → Firmware**. Continue to step 3 if it reports v26.1202 or newer.
2. For an earlier EFU-capable version, copy `mega-pro-fw-v26.1202.efu` to a browsable location on the cartridge microSD. Select the file in the PRO menu and start the update from its EFU file menu. Leave power on until it completes and verify the reported version. For an older cartridge actually running **below legacy OS 4.20**, first obtain `MEGAOS-V4.20.zip` from Krikzz, extract its `MEGA` folder to the microSD root, then boot into 4.20 before launching the EFU. Use this legacy bridge only when required. [PRO manual, pp. 6, 10 and 14](https://krikzz.com/pub/support/mega-everdrive/pro-series/mega-ed-pro-manual.pdf) · [EFU instructions](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/efu-install.txt) · [Legacy OS 4.20](https://krikzz.com/pub/support/mega-everdrive/pro-series/firmware/legacy/MEGAOS-V4.20.zip)
3. Verify that your unmodified Neverhood Mega Drive ROM has CRC32 `1520627B`. Copy the ROM and extracted `NeverHood, The.ips` into the same microSD folder outside the system folder. Give the ROM and IPS identical basenames, for example `NeverHood, The.bin` and `NeverHood, The.ips`. Select and launch the ROM from the cartridge menu. The published procedure requires no hand edit to the header, forced mapper setting, or external IPS utility. [Krikzz release instructions](https://krikzz.com/forum/index.php?topic=14378.0#msg97410) · [PRO manual, p. 12](https://krikzz.com/pub/support/mega-everdrive/pro-series/mega-ed-pro-manual.pdf)
4. To remove the game patch, move its IPS away from the ROM or rename it so the basename no longer matches. Return to the cartridge menu and select the ROM again. The on-card ROM remains byte-identical. The unpatched Neverhood image may still need its original mapper. The firmware update is separate and can stay installed. The cited release and manual give no v26.1202-specific rollback procedure. Deleting the EFU only removes the installer from microSD. [PRO manual, pp. 6 and 12](https://krikzz.com/pub/support/mega-everdrive/pro-series/mega-ed-pro-manual.pdf)

## Mapper and ROM evidence

**Documented interface.** Extended-SSF exposes eight 512 KiB windows within `$000000–$3FFFFF`. A 68000 word write to the corresponding write-only register selects a physical bank by its low five bits. CTRL0 additionally controls register protection, memory write protection, the cartridge LED and the `#CART` signal. The P bit must be set for CTRL0 access. [Krikzz Extended-SSF specification](https://krikzz.com/pub/support/mega-everdrive/pro-series/extended-ssf.txt)

| Window start | Control register | Window start | Control register |
| --- | --- | --- | --- |
| `$000000` | `$A130F0` | `$200000` | `$A130F8` |
| `$080000` | `$A130F2` | `$280000` | `$A130FA` |
| `$100000` | `$A130F4` | `$300000` | `$A130FC` |
| `$180000` | `$A130F6` | `$380000` | `$A130FE` |

**Verified in the released IPS.** Inspection decoded 26 IPS records without applying the patch or obtaining the game ROM. The reset vector at file offset `$000004` becomes `$044C96`, the TRAP #15 vector at `$0000BC` becomes `$044BAA`, and the checksum at `$00018E` becomes `$59D2`. This IPS leaves the console identifier, ROM bounds, SRAM header and region fields untouched. It contains no IPS truncation or target-size trailer. The technical observations below come from the 1,376-byte IPS record at `$044B68`, decoded using the repository's 68000 objdump with that load address.

- Startup at `$044C96` initializes the Extended-SSF window registers, performs cartridge setup and jumps to the original startup at `$000200`. The TRAP handler consumes an inline command word at the return PC to dispatch bank and save operations.
- The bank routine at `$044D0E` rejects logical banks `$A8` and higher, rejects window indices above seven, and restricts window zero to bank zero. Banks 0–15 map directly. Requests for higher banks look up or fill cache slots backed by physical banks 16–29. Its victim search skips banks in the window table. `$044DDE` programs the selected window through the Extended-SSF word registers. The backup-RAM path maps bank 31 at `$200000` and restores that window's gameplay bank afterward.
- On a miss, `$044F4E` sends logical file offset, physical destination offset and length as part of the cartridge transaction. Both offsets are calculated in 512 KiB units, and the length is `$80000`. The added code sends command/data bytes through `$A130D1` and polls `$A130D2`. The announcement identifies microSD as the source. The register uses here describe this patch. They do not establish a general firmware ABI or maximum addressable file size. The setup and transfer paths include a VDP DMA-idle check and Z80 bus coordination.

**Emulators.** MAME's standard Super Street Fighter II mapper and Genesis Plus GX's SSF2 path establish conventional bank-switching support. The reviewed sources and vendor release establish no stock MAME or BlastEm support for this exact PRO microSD command path. A report of the original Neverhood ROM running in BlastEm is evidence about that ROM and does not validate the PRO-patched variant. Emulator behavior for the patch and a physical console launch were outside this archival check. [MAME cartridge source](https://raw.githubusercontent.com/mamedev/mame/master/src/devices/bus/megadrive/rom.cpp) · [Genesis Plus GX cartridge source](https://github.com/ekeeke/Genesis-Plus-GX/blob/master/core/cart_hw/md_cart.c) · [BlastEm release notes](https://www.retrodev.com/blastem/changes.html) · [Neverhood community test](https://www.reddit.com/r/SEGAGENESIS/comments/1ya3krx/the_neverhood_smd/)

## Implications for Rastan Genesis

A future PRO-streamed Rastan would need native code and a specific storage layout. Enabling a menu setting or applying the Neverhood IPS cannot add banking to Rastan's existing absolute pointers. The current link script places the boot section at `$000000`, the wrapper at `$070000`, and cartridge-readable audio on a `$8000` boundary. The canonical gate checks the linear ROM size and the ROM-end field at header offset `$1A4`. [Linker script](../../apps/rastan-direct/link.ld) · [Canonical ROM verifier](../../tools/translation/verify_canonical_rom.py)

A separately authorized mapped target would need to pin vectors, bank management code, interrupt paths and any code/data used during bank changes. Offline generators would assign assets to banks and publish bank/offset descriptors. Graphics, sprite, audio and other direct-pointer consumers would need explicit residency at each read. A bank used as a VDP DMA source must stay mapped until the transfer completes. Link layout, reflow/relocations, emitted headers and checksums, ROM gates, and MAME/hardware validation would need to reflect the selected mapper's contract. A physical PRO test would be required for SD latency and mapper behavior.

Extra cartridge ROM space leaves Genesis VDP VRAM, CRAM and work RAM capacities unchanged. Shared ROM graphics, exact deduplication, geographical asset residency and native Genesis VDP/SAT translation remain the architecture. This task adds no semantic cut, chip-tail removal, compatibility bridge, palette decision or build. It creates no project issue or known finding to index. OPEN-017 is context only and gains no hardware evidence. OPEN-006 and the R3-S1 checkpoint remain at 0246, awaiting visual review of the two-color flame artwork.

## December 4, 2026 follow-up

Krikzz released SSF-FS as a reusable library. Its source confirms the same FIFO seek and read-to-cartridge-memory commands as the Neverhood IPS, and exposes cache and backup-RAM handling through a public C API. The archive and technical reference document the source-imposed 32-bit file-offset limit separately from the IPS's title-specific 168-bank bound. [SSF-FS library contingency reference](krikzz_mega_everdrive_pro_ssf_fs_library.md)
