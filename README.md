# Handover

An interactive computational artwork about the gap between the control people feel and the control they have.

**[Open the work](https://sepidakz.github.io/handover/)** (about 90 seconds, works with a mouse, a finger or the arrow keys)

You draw one unbroken thread of silk fibres. While you draw, a small neural network learns how you move. Then control starts to pass between you and it, without a signal. At the end you are asked how much was yours. Then the thread comes apart into the two drawings it was made from: movement from your hand, and movement from the machine.

## Two different things

The answer you give is a feeling: how far the drawing seemed your own. The figure that follows is a distance: how much of the line's length came from your hand. The work shows them in different colours and different words, because movement is not agency, and neither one settles who made the drawing.

## What is real

- **The learning.** A recurrent network (GRU, 32 units, mixture-density output) starts from random values and is trained in the browser on about 17 seconds of the participant's own movement. No server, no pre-training, no data stored.
- **What it learns.** Speed and turning, 30 times a second. It never sees position, images or meaning.
- **The measurement.** Every step of the line is the sum of the hand's part and the machine's part. The two drawings in the reveal are those two sums at their true size.
- **How long it listens.** Usually 17 seconds of movement, at any speed. After 45 seconds, 12 seconds of movement is enough; after 75 seconds, 8 is. With less than that there is no machine, and the learning phase ends.
- **When learning fails.** Slow training is cut short after about 8 seconds and the best version so far is used. If there is no worker, the same training runs in the page. If nothing sound comes of it within about 15 seconds, the participant draws alone and is told so. A rule never takes the machine's place.
- **What is only a rule.** The balance of control follows a hidden schedule. If the line leaves the view, a rule turns the machine's part back, and this counts as the machine.

## Evidence

Tested on timed strokes from 60 people in the [Omniglot](https://github.com/brendenlake/omniglot) dataset, 17 seconds each, none of them used for tuning.

| Test | Learner | Simple rule |
| --- | --- | --- |
| Distance from the person's real movement when running alone (another real person: 1.34) | **1.23** | 1.75 |
| Closer to the person when running alone | **53 of 60** | 7 of 60 |
| Resembles its own person rather than another (chance: 50%) | **80%** | 67% |

It also predicted unseen movement better than a stronger rule with six steps of memory for 50 of 60 people. `proof.png` shows six of these people beside both machines.

With less movement it knows people less well. The share of comparisons in which it resembled its own person:

| Movement learned from | Learner | Simple rule |
| --- | --- | --- |
| 17 s | 80% | 67% |
| 12 s | 78% | 71% |
| 8 s | 70% | 67% |

## Tests

`python tests/regression.py` (needs Playwright) checks that slow drawing is learned from as it was made, that the learning phase always ends, and that an early answer is never overwritten.

## Limits

- Omniglot has short strokes. Long continuous lines have not been tested with real participants.
- The machine catches pace, pauses and corners, not intention. It moves about 20% slower than people do.
- On steady, even loops the simple rule does as well or better.
- The measured share describes movement. It is not a measure of agency or authorship.

Written in plain JavaScript, WebGL 2 and GLSL, with no libraries. Typeface: Afacad Flux (SIL Open Font License).

Made by Sepideh Zamani, LucidaLab. Code written with Claude.
