# Carodo Medals

Status: visual baseline for the Passport's Milestones (owner, 2026-11-23). The concept, the medal's
structure, the kind colours, the metal tiers and the layout are fixed; the SwiftUI build follows
`medals.html` (v3, the default view) and is checked on a device at the smallest size.

![medals](medals.png)

## The medal

- **Shape:** a round ring in the tier's metal around a painted scene, the number on a banner across
  the lower face (after PathTracker's banner). No ribbon.
- **The tier is the metal:** Bronze (deep, satin) · Copper (bright, polished) · Pewter · Graphite
  (copper inlay) · Brass · Pearl. Tiers 5 and 6 exist only on Road Miles. The scene's light follows
  the tier: dawn, midday, golden hour, dusk, night, then the Earth.
- **The kind is the picture and its colour:** Road Miles `#BD8053`, a plain road straight to the
  horizon (not the mark's road); Faithful Car `#CB5255`, the car; Provinces `#219B86`, mountains.
  The mark's wheel is the sun (the moon at night) on every medal.
- **States:** Earned in full colour; Next grey with a faint track and the real progress in the
  kind's colour around the ring; Locked grey and faded. Dark Mode fades Next and Locked further so
  they never glow. A copper dot marks a medal not yet seen.
- **Small sizes** (the Passport row): the number alone on the banner, larger; the unit is in the
  label under it.
- **Motion:** once, never forever: the medal turns once when opened and a light crosses the metal;
  a drag tilts it; Reduce Motion rests. SwiftUI only, no SceneKit.

`#v1` and `#v2` in the page's address show the two directions left behind: v1 was PathTracker's
anatomy (rosette, scroll, ribbons, stars), v2 a tyre.
