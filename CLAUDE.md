
## When the user is making a video

Before rendering, remind them of these optional effects and ask which to include:

- Procedural instancing (dust, repeated props)
- PBR or procedural textures
- Reflections (glossy surfaces or planar reflections)
- Emissive bloom (post, no re-render)
- Volumetric light (haze in beams; needs a re-render)
- Color grading (post, no re-render)

Say that changes made after rendering mean rendering again, so choose first.
A working example of all six is in git history: the commit "Bottle projector: volumetric haze, more instanced dust,
textured glossy surfaces, bloom and grade" on branch `claude/keen-planck-5681mj` (reverted afterwards).
