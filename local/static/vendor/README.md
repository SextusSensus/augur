# Vendored browser libraries

The dashboard's 3D viewer (`local/static/viewer.js`) imports these through the import map in
`local/dashboard.html`; the server serves them at `/static/vendor/...`, so the viewer works offline.
They are the versions `spatial/frontend/package-lock.json` pins, unmodified. Both are MIT (`LICENSE` beside them).

| Package | Version | Source tarball | npm integrity (matches the lockfile) |
|---|---|---|---|
| `three` | 0.185.1 | https://registry.npmjs.org/three/-/three-0.185.1.tgz | `sha512-5aojFCXKwnjBRZvUnt3WFfEcvUJgkN5LlijRFN95hMy8WVkG4I0QNcJE+OuWvuJ0bOdStrbfXn0pkd6/QyiAlg==` |
| `@mkkellogg/gaussian-splats-3d` | 0.4.7 | https://registry.npmjs.org/@mkkellogg/gaussian-splats-3d/-/gaussian-splats-3d-0.4.7.tgz | `sha512-0vy9/i9sJLFH/v3WJZ4axCsqjkToe8UsV3xY7bvK5EUC0akiRsWZODoCiSzpxhTLNyzSKTsyQKozIFeNA5RWRA==` |

Each file below is copied from `package/<path>` in its tarball; the same file is at
`https://cdn.jsdelivr.net/npm/<package>@<version>/<path>`.

| File here | Package path | sha256 |
|---|---|---|
| `three/build/three.module.min.js` | `build/three.module.min.js` | `86bcee248b64f44bcfc23c331ae74619061957d59cab040171dcb6fb5900beb6` |
| `three/build/three.core.min.js` | `build/three.core.min.js` | `05b2609338c76cd65daf74f3ac515bc9a5045e1b3b33edc07d8c9bd55250fa90` |
| `three/examples/jsm/controls/OrbitControls.js` | same | `faabb4e8dfd9235ee4a9fd7c9a3d75f90f1689dbd4944bd6fd32117dacec5f93` |
| `three/examples/jsm/loaders/GLTFLoader.js` | same | `97642d720f16cc9a0c9844934198e4d0c023bea8e89576d0f7545d03b2d103d2` |
| `three/examples/jsm/loaders/PLYLoader.js` | same | `67b8c1015209b89081a92fdd69dc9df4a61284c3e9f8bb5380e441e4c64e5111` |
| `three/examples/jsm/environments/RoomEnvironment.js` | same | `55f466192cc84298755a424c5e040345006b2ee1455589b3b54126c2ea4123f4` |
| `three/examples/jsm/utils/BufferGeometryUtils.js` | same | `5c552223a9309883743b80538d6e9cdb45e3227f30d3ec56fb2c39b46e78d595` |
| `three/examples/jsm/utils/SkeletonUtils.js` | same | `b1632a703206c3d830de9fcbe515696770d04b71a15ee6b50afa6d2c3298c86f` |
| `three/LICENSE` | `LICENSE` | `8b378ebe60e2fe500158cb0ac71cb5e8b7d92953c2abcc63a0eb90499653b5bc` |
| `gaussian-splats-3d/build/gaussian-splats-3d.module.js` | `build/gaussian-splats-3d.module.js` | `f273394134c9174e49bf42bb4ea0945caaad4fdd63023b8996cc6cd248f52a6b` |
| `gaussian-splats-3d/LICENSE` | `LICENSE` | `eaf88512a83fc007481fee3c10b6b6e3dbab64bd6d0d3c64416decf86dbc9440` |

`GLTFLoader.js` needs the two `utils/` files. No glTF decoders are vendored: the object worker exports
plain glTF with `EXT_texture_webp`, which the browser decodes. A Draco, meshopt or KTX2 model would need
the matching decoder from `three/examples/jsm/libs/` added here and registered in `viewer.js`.

To check the files: `sha256sum -c` against the table, or re-download the tarballs and compare
`openssl dgst -sha512 -binary <tgz> | openssl base64 -A` with the integrity column.
