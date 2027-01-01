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

## Captured jump and landing

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

- Source: [CMU Graphics Lab trial 118_02, standing jump](https://mocap.cs.cmu.edu/search.php?subjectnumber=118). The official [CMU FAQ](https://mocap.cs.cmu.edu/faqs.php) permits copying, modification and redistribution; [CMU's homepage](https://mocap.cs.cmu.edu/) allows use in commercial products but prohibits reselling the capture data directly.
- BVH conversion by Bruce Hahne, [official CMU resource listing](https://mocap.cs.cmu.edu/resources.php), retrieved from [una-dinosauria/cmu-mocap, 118_02.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/118/118_02.bvh), SHA256 `1a989143686b3d3cde2dbdf88c139b0bd3f1044c92ebacdabccccb9af54094e1`.
- Derived jumpCapture frames 333–410 and landCapture frames 410–458, original 120 Hz, resampled ~40 Hz. Root forward movement and absolute captured jump height removed; local sole correction follows the existing game physics height, while captured arm swing, knee flexion, pelvis recovery and torso rotation remain. Capture landing phase matches each existing mode timer (0.32 s main and 0.24 s peaceful). Existing 43 tracks unchanged, original action fallback retained; no game world movement, collision, gear mechanics or car pose changed. Source BVH not shipped.

## Captured default TWIST dance

The same licensed CMU Graphics Lab database provides actual actor dancing and a matching subject standing calibration.
- Source [CMU subject 141, trial 12 Dance, Twist and trial 16 Wave Hello](https://mocap.cs.cmu.edu/search.php?subjectnumber=141). See the [official redistribution terms](https://mocap.cs.cmu.edu/faqs.php) and [BVH conversion credits](https://mocap.cs.cmu.edu/resources.php). The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- [141_12.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/141/141_12.bvh), source SHA256 `c584d1db3847d1c8c538b8f68e40ade76036c561d766865474aba48e7001337d`; [141_16.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/141/141_16.bvh), SHA256 `d428d2c4fa8873d077537567ad32c95b9687a479a10522d314b203fddea37daf`. Motion-capture BVH conversion by Bruce Hahne. No source file or mesh shipped.
- Captured dance frames 110–425, neutral calibration trial 141_16 frame 270, both 120 Hz. Retargeted fixed actor heading and measured local sway, natural arm rotation and alternating leg pivots; 215 samples across two looped phrases matching previous 5.333333 s game/network clock. A short quaternion seam and fixed limb-length correction smooth the repeat. Source stationary foot contacts (not all dance frames) are anchored; source swivel motion remains elsewhere. No root path, weapon animation, music/audio, or other game mechanic changed. All 45 previous animation/hand tracks remain byte-for-byte unchanged. Freestyle and Macarena remain unchanged.

## Captured social hello wave

- Licensed [CMU subject 141, trial 16 Wave Hello](https://mocap.cs.cmu.edu/search.php?subjectnumber=141), [official redistribution terms](https://mocap.cs.cmu.edu/faqs.php). The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- [141_16.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/141/141_16.bvh), SHA256 `d428d2c4fa8873d077537567ad32c95b9687a479a10522d314b203fddea37daf`; BVH conversion by Bruce Hahne. Active gesture frames 1–239 at 120 Hz, calibrated to same subject neutral frame 270, retargeted to each actual model; 73 samples across the existing 1.8 s interaction period. The source arm raise, lowering and subtle weight shift are preserved, root translation removed except bounded local body sway. Source planted-foot intervals use existing terrain-aware IK; fixed limb lengths retained in blends. The bridge now evaluates wave phase from its actual gesture timer instead of an unrelated looping absolute clock. Existing interaction trigger, cooldown, duration, phone and other gesture timing, all previous 46 pose/hand tracks remain unchanged. No source raw files shipped.

## Captured Freestyle (Charleston routine)

- Licensed [CMU subject 103, trial 3 Charleston and trial 2 range-of-motion calibration](https://mocap.cs.cmu.edu/search.php?subjectnumber=103), [official redistribution terms](https://mocap.cs.cmu.edu/faqs.php). The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- [103_03.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/103/103_03.bvh), SHA256 `d07ac25e9e4d63654bc27a88e58170573971d643225857d1b26f7751f061ba9f`; [103_02.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/103/103_02.bvh), SHA256 `d57cd83830ee3ef41d0a1507bba659b34b0bdf023308386628d560c8535abd76`; BVH conversion by Bruce Hahne.
- Actual recorded 120Hz dance frames 35–380, subject-matched standing calibration frame 107. A matched two-figure phrase is repeated three times in 313 samples, preserving the existing 7.833333 s Freestyle game/network cycle. Source forward trajectory removed, bounded in-place weight shift and alternating kicks retained. Quaternion seam blending, original limb lengths and measured stance pins retain grounded motion. No music, source mesh, source raw file, or other choreography copied. All 47 prior pose/hand tracks remain byte-for-byte unchanged; previous Twist and Macarena style behavior remains intact.

## Captured paired street conversation

- Licensed [CMU subject 18, trial 8 conversation – listener](https://mocap.cs.cmu.edu/search.php?subjectnumber=18&trinum=8) and [subject 19, trial 8 paired participant – speaker](https://mocap.cs.cmu.edu/search.php?subjectnumber=19&trinum=8), actual simultaneous 120Hz two-person motion capture, [official redistribution terms](https://mocap.cs.cmu.edu/faqs.php). The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
- [18_08.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/018/18_08.bvh), SHA256 `b57e6ba15cf2bde4e6e4233da53425dde6d91952fb2bff17a89c5fce18a1a0ce`; [19_08.bvh](https://github.com/una-dinosauria/cmu-mocap/blob/master/data/019/19_08.bvh), SHA256 `ec71249b3b3315325a57268e3d26b8b06fc895007573d60b78a9805e3295b845`. BVH conversion by Bruce Hahne.
- Both participants at source frames 580–940; listener neutral calibration frame 600, speaker frame 1930, 121 retargeted samples each, original 3-second speaking turn. Existing paired 12-second street conversation uses caption role alternation with the same clock, so listener and speaker poses differ, smoothly exchange roles on each existing turn, and stop naturally. Actual head/torso/hand movement and measured stance intervals retained; no translated actor root, no dialogue/audio modifications, no change to captions, topics, input rules or gameplay. Scripted conversations without the actual pair metadata retain old behavior; all 48 prior pose/hand tracks remain byte-for-byte unchanged. No raw source files shipped.
