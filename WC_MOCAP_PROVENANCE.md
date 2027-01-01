# Wurst City captured locomotion attribution
**The 100STYLE Dataset – Ian Mason**, originally recorded with an XSens motion capture system at 60 fps, as described at [the original project page](https://www.ianxmason.com/100style/).
- License: [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).
- Skeleton GLB conversion: [codepawl/100style-glb](https://huggingface.co/datasets/codepawl/100style-glb). Only bare source skeleton animation files were downloaded; no third-party mesh or game asset was copied.
- Research: Mason, Starke and Komura, *Real-Time Style Modelling of Human Locomotion via Feature-Wise Transformations and Local Motion Phases*, ACM 2022, [doi:10.1145/3522618](https://doi.org/10.1145/3522618).

The source capture windows below were retargeted to Wurst City's existing original 18-joint character skeleton and the seven existing native-rig source model families. The retarget preserves recorded pelvis, shoulder, spine, head, upper/lower limb motion and measured foot contacts; the clip is sampled at 40 Hz, normalized to runtime displacement; a short quaternion seam closes the loop. The original source-skeleton files are **not** shipped. 34 existing non-locomotion animations and hand tracks are byte-identical. No GTA assets, animations or recordings are used.

| Source | Derived animation | Exact source | SHA256 |
| --- | --- | --- | --- |
| Neutral_ID | idle frames 180–420 | [Neutral_ID_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/Neutral_ID/Neutral_ID_skeleton.glb) | `d9e1f51f4e8f9ca471d018005eb8144abaf0439402b4a3e1fcd92f75415828fe` |
| Neutral_FW | walk 215–294 | [Neutral_FW_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/Neutral_FW/Neutral_FW_skeleton.glb) | `2b224973d59f6a9df456c4722cba238db26837e6d66b1ab6e95f906355ffdd81` |
| Neutral_FR | run 107–155; jog 155–205 | [Neutral_FR_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/Neutral_FR/Neutral_FR_skeleton.glb) | `0ab0d9c2651c2f4fdf23fabe2e9dc70fafac0c5ce5697516ff028726d17832c3` |
| BigSteps_FW | fastWalk 141–235 | [BigSteps_FW_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/BigSteps_FW/BigSteps_FW_skeleton.glb) | `0ae1104fb910edd6872d67315741f2cf2cdd50d76e492912768d39ba91cdc50f` |
 
The licensed actor locomotion is distinct from the original mesh assets, which retain their separate provenance. This patch is a locomotion update, **not** a claim of full body/face/finger motion capture or redesign of every action.

## Captured start, stop and turning update

The same 100STYLE CC BY 4.0 actor corpus supplies four non-looping transition captures. Start and stop windows have verified two-foot resting endpoints. The captured turn angles are **not** applied to game actor yaw; the source root translation and turning heading are removed before retargeting. The animation layer blends source body anticipation and smaller measured leg adjustment over the verified moving foot-contact gait, and eases the final stop using source contact frames. All previously published 39 pose/hand tracks remain byte-for-byte unchanged.

| Source | Derived animation | Exact source | SHA256 |
| --- | --- | --- | --- |
| StartStop_FW | startMove frames 16638–16698; stopMove 14643–14703 | [StartStop_FW_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/StartStop_FW/StartStop_FW_skeleton.glb) | `1177b84d592b863a152d126fefab558a88e11c53ae0033db0c57319b1cdf135b` |
| Neutral_TR1 | turnRight frames 1836–1890 (+89.1°); turnLeft 3789–3843 (−90.4°) | [Neutral_TR1_skeleton.glb](https://huggingface.co/datasets/codepawl/100style-glb/resolve/main/skeleton/Neutral_TR1/Neutral_TR1_skeleton.glb) | `04d47069830e9c8d3414f2ed86cd23c79d438faabb6831e3e51bd8cd6e8a8e10` |

**Upright locomotion correction:** the previously captured BigSteps_FW fastWalk track stays byte-identical in the asset for compatibility, but normal walking no longer selects it because its oversized steps caused excessive pelvis compression. Normal walking uses the licensed neutral actor walk at walking speeds, with a shorter physical stride cap. Per-rig idle pelvis calibration constrains extra downward compression; leg IK keeps the measured shoe targets and trims only unreachable horizontal reach. This is a presentation correction, not a change to actor movement, collision, elevation or any special action.
