Augur 3D view, offline

This folder is one Gaussian-splat world from an Augur spatial job and the viewer the Augur
dashboard uses (three.js and gaussian-splats-3d, MIT, in vendor/). It needs no Augur server and no
internet connection.

To open it: double-click serve.py (needs Python 3), or run "python serve.py" in this folder. It
serves the folder on http://127.0.0.1:8800 and opens your browser there. Any static file server
works too, for example "python -m http.server" or "npx serve".

Opening index.html directly from disk (file://) does not work: browsers block module scripts and
file downloads on file:// pages. The splat is not embedded in the page because it can be hundreds
of megabytes.

Drag to orbit, right-drag or arrow keys to pan, scroll to zoom. Level turns the view to the
horizon; Reset view goes back to the start.

Files: scene.json (which splat file, the start camera and world up), scene-splat.ply (fitted 3D
Gaussians, INRIA PLY) or scene.splat (compact), index.html, viewer.js, vendor/.
