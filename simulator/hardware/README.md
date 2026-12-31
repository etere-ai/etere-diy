# The hardware, to turn in the hand

`room.mjs` puts a board in a page: the device, its bare board where there is one, its pins and wires. Touch a part to learn what it is, or
a line of the list to see where the part sits. Used by the simulator, by Etere Studio and by [etereai.com](https://etereai.com).

```html
<link rel="stylesheet" href="hardware/room.css">
<div id="here" style="height: 500px"></div>
<script type="module">
  import { room } from './hardware/room.mjs';
  room(document.querySelector('#here'), 'embed', { bare: true });   // knob, dial, embed, embed4732, pager, rotary, advance
</script>
```

`live(canvas)` puts the display of the simulator on the glass of the model.

- `models/`: made in Blender by [hardware/models.py](../../hardware/models.py), made small by `scripts/models.sh`. They are drawings, not the makers' files:
  the tracks of the ready-made boards are ours. The T-Embed SI4732 and the T-LoRa Pager have no published board to draw from: only their case is here.
- `boards.json`, `wiring/`: written by [hardware/pins.mjs](../../hardware/pins.mjs) from the sources of the boards.
- `shop.json`: where the boards and the radios can be bought, a copy of etereai.com/hardware/shop.json. **Its links are affiliate links of Etere.AI**.
- `three.mjs`: [three.js](https://threejs.org) 0.188.0, MIT, only the parts used here.
- Connectors, chips and resistors come from the [KiCad libraries](https://www.kicad.org/libraries/license/), CC-BY-SA 4.0 with their exception for designs.
