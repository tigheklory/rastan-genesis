# Genesis NTSC rope race across invincible Builds 0578–0606

All 27 invincible ROMs in the 0579–0605 gap ran three trials. Build 0578 was rerun directly from its numbered invincible ROM to confirm the reference. The preceding 0606 result was preserved and included in the comparison.

| Build range | Completed trials per build | Frames to first rope | Emulated time |
| --- | ---: | ---: | ---: |
| 0578–0580 | 3/3 | 785 | 13.100201 s |
| 0581 | 0/3 | No timing | No timing |
| 0582–0596 | 3/3 | 785 | 13.100201 s |
| 0597–0606 | 3/3 | 786 | 13.116889 s |

The first measured change is 0596→0597. The start remains frame 368 and the first attachment moves from frame 1153 to 1154. This is +16.688 ms (+0.127%) on this route. Build 0597 is the intermediate candidate in the 0299 fortress integration report. The benchmark locates the change between builds. Its results measure the first-rope route and leave the responsible code path and overall rendering throughput undetermined. The 0606 standing-water correction measures the same as 0605.

In all three 0581 attempts the harness never armed the timed start and exited at the 12,000-frame budget with record $0001, player state $0003, X=$0020 and Y=$0000. The raw trials preserve the failed attempts without assigning a timing.

Reused tools/mame/run_rope_attach_performance_benchmark.sh, its Lua route and summarizer under Genesis NTSC MAME 0.276. All completed trials reached record $0003 with player state $0004. Emulated frame time is the reported metric. Existing ROMs and issue statuses were preserved. [Per-build times, ROM hashes and trial locations](../../states/traces/rope_benchmark_builds_0579_0606_invincible/results.tsv).
