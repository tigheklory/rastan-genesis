# R3-S1 terrain palette availability

Each line reads index 0 through F. The JSON records the words, owners and exact use IDs.

| Configuration | L0 | L1 | L2 | L3 |
|---|---|---|---|---|
| entry-46 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0TTTMMMMTTTTMTMM` | `0T..T.TT........` |
| 46-47 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0TTTMMMMTTTTMTMM` | `0T..T.TT........` |
| 47-48 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0MTMMMMMTTM.MTMM` | `0T..T.TTT..T.T..` |
| 48-49 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0MTMMMMMTTM.MTMM` | `0T..T.TTT..T.T..` |
| 49-50 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0MTMMMMMTTT.MTMM` | `0T..T.TTT..T.T..` |
| waterfall | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0MTMMMMMTTT.MTMM` | `0TTTT.TTTT.TTTWW` |
| 51_52 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0MTMMMMMTTTTMTMM` | `0TTTTTTTTT.TTTWW` |
| 52_53_qualified | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0TTMMMMMTTTTMTMM` | `0TTTTTTTTTTTTTWW` |
| 53_54 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0.T.T..T.TTT....` | `0TTTTTTT.TTT.TWT` |
| 54_55 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0.T.T..T.TTT....` | `0TTTTTTT.TTT.TWT` |
| 55_56_opaque_prefix | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0.T.T..T.TTT....` | `0TTTTTTT.TTT.TWT` |
| bank2_before_sunset | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0?T?T??T?TTT????` | `0TTTTTTT.TTT.TWT` |
| exterior_3 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| exterior_4 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| exterior_5 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| 56_57_3 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| 56_57_4 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| 56_57_5 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTT.TTT.TWT` |
| 57_58_3 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0FFFFFFFFFFFFFWT` |
| 57_58_4 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0FFFFFFFFFFFFFWT` |
| 57_58_5 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0FFFFFFFFFFFFFWT` |
| 58_59_prefix_5 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTTT.......` |
| 58_59_prefix_6 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTTT.......` |
| 58_59_joint_6 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTTTTTTTTTT` |
| 59_60_6 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTTTTTTTTTTTT` |
| 60_61_6 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTMMTTTTTMFTM` |
| 60_61_7 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTMMTTTTTMFTM` |
| 61_exit_6 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTMMTTTTTMFTM` |
| 61_exit_7 | `LLLLLLLLLLLLLLLL` | `SSSSSSSSSSSSSSSS` | `0QQQQQQQQQQQQQQQ` | `0TTTTMMTTTTTMFTM` |

**L** authored L0 reservation. **S** reserved for sprites. **0** transparent index.
**T** terrain. **M** shared A/B. **Q** original sunset destination. **W** active animation destination.
**F** qualified ordinary vacancy with owner handoff. **.** no consumer in this inventory, inspect adjacency.
**?** protected by the aperture handoff or unresolved background case.

Before reuse, restore the prior owner on reversal or checkpoint entry and honor pending arcade-writer state.
L3:1–13 are vacant in the qualified 57–58 scope. Late cliff staging ends that vacancy. L3:13 remains vacant in the ordinary fortress scopes. L2 stays sunset-owned through the terminal hold.
Index 0 on L0 is the authored black backdrop. Use records distinguish every nonzero opaque black index.
