# Harbour frame comparison

See the [revised demonstration](#revised-demonstration) for the follow-up. This is a critique of an earlier 30-second `Harbour.mp4` (SHA-256 prefix `e3c0c786cbafeda4`, 1920 × 1080, 24 fps), against the [timed draft](../../../../examples/harbour/techniques.json) and [Pinterest index](harbour.csv). It is **sampled frame evidence only**. No real-time playback, audio judgment, render approval or completed repair is claimed. The draft and demonstration have differences. Never treat one as proof the other was executed.

The inspection covered six distributed thumbnails for each of 116 indexed excerpts, three denser boards and selected decoded frames from R355, R250, R333, R047, R204, R189, R187, R122, R256 and R205. Only selected frames of the render were inspected. Source numbers below are zero-based decoded pictures in the archived renditions. Times are approximate seconds from their first picture. The listed states show what was visible **by** those times. They do not guarantee the first frame of a change. Film frames are absolute, with local frames starting at 0, 240 and 480 respectively. Proposed fixes are original design decisions. No reference media accompanies these notes.

## V01 · Find the ticket

**Source.** R355 at 30 fps, 360 × 360. At n0 the blue panel hangs above the left half of the desk. The nearest vertical break in the bright wall patch is near x310. At n60 (2 s) the break is near x275, with a bright diagonal behind the desk. At n120 (4 s) it is near x200 and light grazes the lower right corner of the blue panel. The desk remains near the middle as it grows in frame. The light boundary moves relative to objects. A uniform exposure ramp would miss that relationship. R250 n0, 15 and 45 (0, 0.5 and 1.5 s) show a red wash intensifying and receding across a file. That pulsing color would suggest an alarm in this quiet hypothetical.

**Render.** At film f0 the rim conceals the ticket. At f60 (2.50 s) the shadow reaches into the printed region. At f78 (3.25 s) the title sits in the light and the shadow touches the left margin. At f190 and f239 the top edge is nearly horizontal. Preserve the way the light separates paper from pad. The sample does not prove a continuous focus transfer.

**Direction.** Use [the set](../../../../examples/harbour/shots/V01.scene.json). Have motion_3d retain DeskLip and WindowBar, with Ticket on WritingPad at y0.756 m. Move the group by (+0.035, 0, +0.030) m from local f60 to f78. Have lighting_3d keep the cast edge off the central letters by f78. Have camera_3d inspect focus on the rim at entry and the stock on arrival, with the move settled by f190. Check registration during the slide and the 50-frame hold. R333 n120, 135 and 145 (about 4.0–4.84 s) show a sharp nib against an entering pale sheet. At n150 the framing jumps wide. This sample cannot justify calling the move a rack focus. Find a continuous transfer for that separate choice or leave it pending.

## V02 · Match the edge, then indicate a plan

**Source.** R204 n0, 20 and 35 (0, 0.67 and 1.17 s) keep a dark document near the center while the surround changes from white to crowded. This demonstrates an anchor through a change of context. Verify a real matched cut separately. R189 at 24 fps gives the following sequence.

| Picture | Source seconds | Visible state |
| --- | ---: | --- |
| 0 | 0 | Red oval on an oblique map |
| 8 | 0.333 | Raised pin touches the oval |
| 20 | 0.833 | Place label beside the pin |
| 44 | 1.833 | Short black dashes beside the first marker |
| 60 | 2.500 | Longer line and a changed map angle |
| 75 | 3.125 | Second red dot and lower label |
| 80 | 3.333 | Second pin rises from the lower dot |

R187 n24, 48 and 72 (0.8, 1.6 and 2.4 s) show a vehicle, then a growing green trace, then a turn over an existing blue route. A solid traversed trail would suggest recorded travel. Retain only the linkage of symbol and line. Keep the sea fixed and the route explicitly hypothetical. Establishing both shores early is a defensible change to R189.

**Render and return.** At film f239 (9.958 s) the ticket top spans approximately x540–1380 at y405. At f240 (10.000 s) an empty sea replaces it, with the header rule far above. The intended match has no shared edge. Ask frame_2d to register the original illustrated ticket to that span on local f0. Have motion_2d hold it briefly, then park it on the left before the route starts. Compare f239/f240 at native size and at speed. The eye should find the same edge without searching. Verify it survives into the next comparison.

At f285 (11.875 s) both endpoints, the harbour name and the ferry are present. At f309 (12.875 s) the path is already extending. At f336 (14 s, local f96) the vessel is well across the sea. At f398 (16.583 s) “Who boarded?” is legible before its marked 17.6 s cue. Check the spoken take before deciding on a lead. For the [worked timing](../../documentary-motion/SKILL.md), ask motion_2d to start travel at local f96, settle by f164 and emphasize the question at f182. For a curved path of length L, map f96–164 to clamped u in [0,1], then set distance to L × u² × (3 − 2u). Sample the hull pivot and reveal the pre-spaced dashes from that same distance. At local f130 the pivot is halfway by distance. Keep the endpoint clear and the identity empty through f239. Test the question against narration and captions.

## V03 · Keep the question open

**Source.** R256 at 30 fps is more complex than a one-way feed. The initial heading is visible at n0. At n10 (0.333 s) it has moved **up** against the slot. By n21 (0.700 s) a separator and new line appear above the heading. At n46 and n55 (1.533 and 1.833 s) another block holds approximately still. At n69 (2.300 s) it sits higher again. By n84 (2.800 s) more text is visible. Transfer the successive reading rests. Omit the mechanical recoil and printer imagery, which could imply a real passenger list. R122 n60, 80 and 120 (about 2, 2.67 and 4 s) establish bars, add a blank ring and fill the ring alongside the bars. Keep the first claim visible when the second arrives. Reject the percentages. R205 n60, 72 and 84 (about 2, 2.4 and 2.8 s) show a blurred change of framing followed by a widening highlight. Use such emphasis only on a verified passage.

**Render and return.** Film f479 shows the unanswered boarding question. At f480 (20 s) only the background and header remain. At f540 Purchase is visible, at f568 Boarding? joins it, and at f660–665 (27.5–27.708 s) Passenger list? becomes clear. The comparison preserves uncertainty. It loses the incoming anchor, and the final fade dims the question at f713 (29.708 s) to near black at f719 (29.958 s).

Ask frame_2d and motion_2d to carry the empty identity field through the cut, keep Purchase fixed and reveal the complete phrase “Passenger list?” as one unit so the qualifier survives. Resolve whether local f180 means **fully readable** or **start of entrance** before approval. The [example track](../../../../examples/harbour/shots/V03.motion.json) starts the final reveal at f180 and finishes at f192, while the draft asks for a hold from f180. For a full hold from f180, end the entrance there after checking the spoken cue. Check the unassembled clip first. Have motion_2d remove a baked-in fade or finishing_editor remove a fade introduced during assembly. Retest f479/480, f660, f713 and f719 with captions. The last picture should allow a viewer to distinguish a known purchase from an unverified boarding.

These examples show how to write a repair request. During production use the current candidate keys and approved targets, play both moving assets and follow the [independent review loop](../SKILL.md#5-review-the-actual-motion-and-repeat).

## Revised demonstration

The [eight worked transfers](harbour-transfers.json) use the zero-based visual choices in the [Harbour draft](../../../../examples/harbour/techniques.json). Each entry has a query, source link, media key, observed states, reason for selection, worker instructions and exclusions. R numbers locate the first research pool. T numbers locate the follow-up search. Opaque pin URLs can expire. Recollect and verify the actual media for a new project before using a study.

The revised 30-second technical demonstration has SHA-256 prefix `79ecee817bfaa106`. The 3D and graphic scenes were custom renders for the example. The following are decoded-frame observations. All frame numbers below are local to the named 240-frame shot. Source seconds count from the first picture. An aligned proxy at 24 fps can skip a source picture. Use the original for single-frame decisions.

| Shot | Reviewed change | Observable result |
| --- | --- | --- |
| V01 | R235 supplied the continuous near-to-far transfer that R333 lacked. R355 informed a moving window shadow. | At f0 the rim hides the lower ticket and the upper letters are soft. At f78 the type is sharp. A soft band still crosses the two Rs. The view settles near overhead by f190. No hand or owner appears. |
| V01 → V02 | T003 provided actual axis registration across a cut. The same GPT Image ticket was used on the stock and on the chart. | The ticket occupies x375–1544 and y261–818 on both sides of the cut. The surrounding field changes on V02 f0. The ticket then moves into the corner. |
| V02 | R189 and R187 informed the path and vessel. The first revision let the ring cut into the bow. The repair shortened the vessel's path and extended the last dashes to the marker. | Travel runs f96–164. A gap of water separates the bow from the ring. The harbour label uses 34 px type below the marker. “Planned route” qualifies the diagram. |
| V02 → V03 | T023 showed that the complete question needs its own reading hold. | The opacity key starts at f182. The lettering and blank rule reach full contrast near f197 and keep their position through the cut. The route drops away. |
| V03 | R122 supplied the fixed first claim. R256 informed the staggered reading intervals. In a rejected render a moving mask showed words before their question mark. | Labels now follow each strip's arrival at f28 and f83. “Passenger list?” and the highlight appear together after f166, reach full contrast at f180 and remain visible through f239. |

The audio review moved the first paper cue from the stationary desk to the moving ticket at 11.25 s. Water follows the crossing from 13.33 to 17.30 s. The separate slips have contacts at 20.00 and 22.29 s. The final qualifier has no extra paper effect. The score runs through 29.55 s. This example illustrates technical checks and does not carry a production approval.
