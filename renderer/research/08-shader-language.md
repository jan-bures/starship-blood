# 08 One language for CPU and GPU

Marks: **read** = I opened the source; **reported** = second hand; **estimate** = my reasoning. The Blood source was read in a local copy of commit `9804b03` (23 December 2026). Issues, releases and recent history were checked live on 24 December, when the head was `625e8c7`.

## 1. Recommendation

Build a small source-to-source translator in Blood, outside the compiler. Shader files stay ordinary Blood, so `blood check`, `blood test` and the native build accept them unchanged.

```
shader .blood files
  -> parser of the Blood compiler (blood.parse -> Surface)
  -> own name resolution, type check and subset check
  -> SIR: small, typed, still structured IR (if/loop/switch, source spans)
  -> legalise: specialise generics, buffers and closures; remove enums; integer widths
  -> writers:  GLSL 460 + EXT -> glslang -> SPIR-V   (film)
               GLSL ES 3.00                          (web today)
               WGSL                                  (web, when WebGPU starts)
               SPIR-V directly                       (later, optional)
```

| Order | Step | Serves | Expected gain |
|---|---|---|---|
| 1 | Prototype rewritten in Blood; one source, two GLSL dialects; CPU/GPU comparison test | both | One copy of the sky, materials and plasma. No frame-time gain by itself |
| 2 | Structs, buffers, generated layout and binding code | film first | Removes the class of host/shader layout errors |
| 3 | Ray query, ray tracing pipeline, reordering, specialisation constants | film | Access to what Retina uses today. 20 to 50 % from reordering in path tracers (NVIDIA's figure, unnamed 40-series context, read) |
| 4 | Watch mode with hot reload | both | Faster work on materials |
| 5 | Subgroups, 16-bit, cooperative vectors, as intrinsics | film | Needed for our own neural noise removal |
| 6 | WGSL writer | web | Only when the web renderer moves to WebGPU |
| 7 | Forward derivatives; direct SPIR-V | film | Only on a measured need |

The language does not make shaders faster. The target is parity: translated code within 2 % of hand-written GLSL on our three scenes (a goal, not a measurement).

**Why GLSL first, not SPIR-V.** The web needs GLSL ES 3.00 anyway, and the desktop dialect shares nearly all of that writer. Reordering, cooperative vectors and ray tracing all have GLSL spellings. glslang then handles SSA form, merge blocks and decorations. The cost is one external build tool, not a runtime dependency. Since SIR stays structured, a SPIR-V writer can replace glslang later without touching the front end.

## 2. Blood today

### What helps (all read)

- **Parser.** `compiler/syntax/parse.blood` exports `pub fn blood.parse(src: str) -> Surface fails { Rejected }`. The result (`compiler/syntax/surface.blood`) holds items, expressions, types and patterns in flat arrays, with source spans and attributes. Control flow is still a tree. About 11,300 lines without tests.
- **Precedent for using it as a library.** `bench/wasm/resolver-probe` depends on package `blood`, calls `blood.parse` and `blood.resolve.resolve_presented_at`, and builds to WebAssembly. It is a member of Blood's own workspace, though.
- **`pkg/shader`** goes the other way: shaders are *WGSL text*, parsed, interpreted on the CPU and written out as Metal. No Blood function becomes a shader. Its subset has no matrices, arrays, textures or user structs. It is still the best size guide: `wgsl.blood` 615 lines, `msl.blood` 1,816, `interp.blood` 818.
- **`pkg/gpu`** defines a `Gpu` service and a simulator, no Vulkan driver. Issue #419 lists missing depth, indirect and sampler operations; pull request #274 adds Metal and is open.
- **Vectors.** `pkg/math` `Vec3` is three `f32`. `simd<f32, 4>` has operators, but structs do not.
- **FFI.** `extern service` binds C symbols directly; structs can be `@repr(C)`; `@derive(abi.C)` emits C declarations (`docs/guide/ffi.md`). Enough for Vulkan, as Retina shows.
- **WebAssembly** has 128-bit SIMD but one thread (same file).

### What is missing or risky

- **No GPU target.** Issue #267 (open, no comments) asks for NVPTX and AMDGCN, not SPIR-V or graphics. Its author already rewrites `--emit ir` output into PTX outside the tree and warns that the internal conventions can change in any release.
- **No build hook found.** I found no build script or "run this first" field in `docs/guide/packages.md`. The translator must be a separate program called by our build script.
- **Derives cannot help.** `std/meta.blood` gives a deriver signatures, fields and attributes; I found no function body in it. So `@derive(Shader)` cannot be written today.
- **No arithmetic on structs.** `p + v * t` for `Vec3` is refused; issue #778 (open) asks for it. Until then: `p.add(v.scale(t))`. This is the largest daily annoyance.
- **Speed of change.** 750 commits lie between the two commits above, less than a day apart. The BIR wire version is already 31. Pin the toolchain and copy only the parser.

### Which level to tap

Choose `Surface`: structured, with spans, small enough to copy. We must infer types, which is modest work for a subset without traits; `blood check` remains the authority, so our checker may be stricter but never looser. The resolved `Def` (`compiler/def.blood`) needs the store's name tables. The checked graph (`compiler/cfg/`) and BIR (`compiler/bir/`) are typed, but they are block graphs with ownership and bounds detail, and internal. LLVM IR has lost address spaces and structure.

Another trap: only `sqrt`, `abs`, `floor`, `ceil` and `trunc` are math operations in BIR (`BirMathOp`). `exp`, `sin` and `pow` are ordinary Blood code with bit tricks and `f64` steps (`std/math/`). The translator must catch these *by name*, before their bodies are followed.

## 3. Precedents

| Project | What it does | Lesson for us |
|---|---|---|
| [rust-gpu](https://github.com/Rust-GPU/rust-gpu), 0.11.0 (13 Oct 2026), read | Compiler backend, Rust to SPIR-V; has ray query and ray tracing | Tied to one exact nightly compiler. Needed its own structuriser, inliner, `mem2reg`, specialiser and pointer work. Its guide says buffer device addresses are still unsupported. Differential tests (Rust against WGSL) are worth copying |
| [Slang](https://github.com/shader-slang/slang), v2026.24.2, read | Shader language; direct SPIR-V by default, also GLSL, WGSL, Metal, CPU | Broadest feature set and best yardstick. Its WGSL page lists no ray tracing and no wave intrinsics; its CPU target is "not feature- or performance-complete" |
| [CubeCL](https://github.com/tracel-ai/cubecl), alpha, read | Rust macro builds an IR; variants compiled on demand and cached; CPU runtime | Compile-time constants in the host language beat text macros. Kernels are testable without a GPU |
| [Naga](https://github.com/gfx-rs/wgpu/tree/trunk/naga), read | One IR, many readers and writers; GLSL ES 300+ is "secondary" | A small structured IR with several writers works. |
| [Zig](https://alichraghi.github.io/blog/zig-gpu), Apr 2025, read | Own SPIR-V backend | After about four years (reported) roughly 50 % of behaviour tests passed on Vulkan baseline. General pointers clash with storage classes. |
| [Circle](https://github.com/seanbaxter/shaders), read | C++ shaders in one source, including ray tracing | Pointers in the logical memory model are the hard part; vectors and swizzles had to become built in |
| [Metal 4.1](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf), read in part | C++ dialect | Function constants (scalars and vectors only) replace macros. No `goto`, no virtual functions |
| [Mojo](https://max.modular.com/gpu/fundamentals), read | One language; CUDA, HIP, Metal | Kernels cannot raise or return, and arguments must be `DevicePassable`. No Vulkan mentioned |
| [Julia GPUCompiler](https://github.com/JuliaGPU/GPUCompiler.jl), read | Reuses Julia's compiler; PTX, GCN, Metal, SPIR-V | Shared infrastructure for compute kernels; no graphics path described |
| [Taichi](https://docs.taichi-lang.org/docs/differentiable_programming), read | Python kernels with derivatives | Broken data-access rules can give silently wrong gradients |
| [LuisaCompute](https://github.com/LuisaGroup/LuisaCompute) (base of LuisaRender), read | C++ calls record a syntax tree; GPU backends plus a CPU one with Embree; shader cache | Closest to our purpose. Recording works without compiler access, but needs operator overloading and special `if`/`for`, so it fits Blood badly |

The pattern (estimate): compiler backends for a general language cost years, mainly on pointers and control flow. Translators of a deliberately small subset become useful quickly.

## 4. Targets

| Target | Good | Bad | Use |
|---|---|---|---|
| GLSL 460 + EXT | All ray tracing features, readable | Needs glslang | Film, first |
| SPIR-V | No middle step, exact control | Merge blocks, decorations, layouts, many capabilities | Later |
| GLSL ES 3.00 | Runs on every WebGL 2 phone | No compute, storage buffers or arrays of arrays (read) | Web, now |
| WGSL | Compute in the browser | No ray tracing: proposals [#11056](https://github.com/gpuweb/gpuweb/pull/11056) and [#11054](https://github.com/gpuweb/gpuweb/pull/11054) opened 13 Oct 2026 and are still open (read) | When needed |

SPIR-V demands that every loop header have one back edge, that constructs nest, and that each header strictly structurally dominate its merge block ([2.11](https://registry.khronos.org/SPIR-V/specs/unified1/SPIRV.html), read). Starting from a tree makes this simple. Starting from a graph needs an algorithm such as [Ramsey 2022](https://doi.org/10.1145/3547621) (reported).

Do not share the light transport loop between film and web. Share *leaf functions*: BSDF evaluation and sampling, noise, sky, exhaust density and emission, plasma, random numbers. The outer programs differ too much (estimate).

## 5. The subset

**Allowed:** `f32`, `u32`, `i32`, `bool`, `f16` where enabled; vector and matrix types; plain `@derive(Copy)` structs; fixed arrays; `if`, `match`, `for` over integer ranges, `break`, `continue`, early `return`; free functions and methods; constants.

**Rules:**

1. **Recursion: refused.** Vulkan forbids static recursion ([rule 04634](https://docs.vulkan.org/spec/latest/appendices/spirvenv.html), read), as does GLSL ES 3.00 (read). Use a fixed-depth loop for bounces.
2. **Pointers and views: only as parameters.** A `mut` parameter becomes `inout`. That is copy-in, copy-out, which matches Blood's exclusive `mut` as long as arguments do not overlap. Never return or store views.
3. **Buffers: `[T]` parameters at entry points.** On the CPU they are slices. In the film writer they are a device address plus length; for WGSL, specialise the called function per buffer; for GLSL ES, a `texelFetch` wrapper. Shared writes go through named operations such as `gpu.store(out, i, v)`, because parallel writes do not fit `mut` exclusivity. Issue #267 raises the same open question.
4. **Generics:** make one copy per concrete type. Trait dispatch only when resolved statically; no `dyn`.
5. **Enums:** without payload as `u32`. With payload as a tag plus all fields side by side, for local values only. In buffers use an explicit tagged struct.
6. **Closures:** only as arguments of functions that are always inlined. Blood's closures are already second-class, so this is natural.
7. **Refused:** `Vec`, `str`, `Box`, `Map`, `needs`, `fails`, `defer`, tasks, layers.
8. **Integers.** Blood traps on overflow by default. Require `@overflow(wrap)` on functions that hash or shift, and `u32` loop variables. An unsuffixed counter must be proved to fit 32 bits or be refused. The prototype silently maps `u64` to `int`; that must go.
9. **Bounds:** no checks in release. A debug build writes the first fault (code, line, pixel) into a buffer and stops that path.

### Buffer layout

`math.Vec3` occupies 12 bytes on the CPU. Scalar block layout matches this; WGSL aligns `vec3` to 16 (`pkg/shader/README.md`, read), as `std430` does. Safest is to emit stored structs as single `float` and `uint` members, all aligned to 4, and build vectors on load. Then one layout holds everywhere (estimate; check for a cost on phones). Mark shared structs `@repr(C)`, generate offsets from one table, and test them on the CPU and with a GPU program that reads each field back.

## 6. GPU features

- **Ray tracing.** Expose `ray.trace`, `ray.visible`, `ray.reorder` as Blood functions. On the CPU they call our own BVH; in GLSL they become ray query or hit objects. Keep the main loop in the ray generation shader.
- **Reordering.** Use [GL_EXT_shader_invocation_reorder](https://github.com/KhronosGroup/GLSL/blob/main/extensions/ext/GLSL_EXT_shader_invocation_reorder.txt) (revision 4, Nov 2026, read), not the older NV form. `reorderThreadEXT` works *only in ray generation*, so the translator must reject it elsewhere. Hit objects can come from a ray query, and there is a motion variant for motion blur. Values alive across the call must be saved, so report their total size per call site; this costs time (estimate).
- **Subgroups.** Name them explicitly and give a CPU version with size 1. Never let results depend on subgroup size. Do not assume membership survives a reorder. WGSL has them as an optional feature.
- **16-bit.** Use `f16` for storage first, arithmetic second. Positions, ray distances and densities stay `f32`.
- **Cooperative vectors.** [VK_EXT_cooperative_vector](https://docs.vulkan.org/refpages/latest/refpages/source/VK_EXT_cooperative_vector.html) is ratified (30 Nov 2026, read) and uses ordinary, longer SPIR-V vectors. EXT takes element indices and strides, NV took bytes. Offer one operation, `nn.matvec`, with a plain CPU loop. I found no statement on driver support for the 4070 Ti; query it.
- **Specialisation.** Two levels: compile-time Blood constants for structural choices (separate programs) and Vulkan specialisation constants for scene switches. Retina uses one 32-bit option word at `constant_id = 0` (read).
- **Derivatives.** Not needed for the path tracer. If required, add forward mode on SIR: every float gains a tangent. Leave reverse mode out: [Slang](https://github.com/shader-slang/slang/blob/master/docs/user-guide/07-autodiff.md) needs bounded loops and treats global resources as non-differentiable (read).

## 7. Optimisation, debugging, tests

**Optimisation.** Do only what the driver cannot: specialise, remove unused code, fold constants, inline closures and buffer functions. Leave register allocation and scheduling to the driver. LunarG's published results for `spirv-opt` concern file size (over 60 % together with remapping; reported); I found no trustworthy frame-time study. Retina does *not* run `spirv-opt` on its tracer: a comment in `shaders.ps1` says `-O` zeroed texture reads in the reordering variant on an RTX 5070 (read). So default to off, always run `spirv-val`, and measure per shader.

**Source mapping.** Keep the span on every SIR node, emit `#line` per statement, and pass debug information through glslang so tools show Blood lines. Rewrite glslang and WebGL error messages to Blood file and line.

**Floating point.** CPU and GPU will not be bit-equal. Vulkan requires `+`, `-`, `*` to be correctly rounded, but allows 2.5 ULP for division, 2 ULP for `inversesqrt` and 4096 ULP for `atan`; `fma()` may be a multiply plus an add, and denormals may be flushed ([table](https://docs.vulkan.org/spec/latest/appendices/spirvenv.html), read). Blood compiles with `-ffp-contract=off` (`compiler/emit/cc.blood`), while drivers may fuse unless told otherwise. Consequences:

- Hash with integers only, and require bit equality there.
- For the rest compare with a tolerance per function, and compare whole images statistically.
- `max(x, 0.0)` is defined for NaN in Blood (`std/math.blood`) but not reliably in GLSL. Treat NaN as a bug: test for it in debug builds.
- Mark error-free transformations and ray-offset code `precise`.

**CPU tests.** Three rings: `blood test` on the functions as normal code; a GPU program evaluating each function on about 10,000 fixed inputs against the CPU result; small images of the three scenes.

**Compile time and hot reload.** Parsing and writing a few thousand lines should take milliseconds (estimate); driver pipeline creation dominates. Retina reports 8 to 14 s to open a scene on a cloud T4 without a pipeline cache and under 1 s with one, but no change where NVIDIA's driver already caches (read). So: watch files, translate, compile in the background, keep the old pipeline until the new one is valid, cache by hash of SIR and options. Reject the reload if a buffer layout changed.

## 8. What not to do

- **No GPU backend inside the Blood compiler** now. It moves too fast, and #267 aims at CUDA and ROCm.
- **No LLVM IR or PTX path.** It leads neither to Vulkan graphics nor to the browser.
- **No full Blood on the GPU.** Zig and rust-gpu show the price.
- **No new dialect,** also not for vector operators. As soon as `blood check` rejects a file, CPU tests are lost.
- **No generated code edited by hand.** Allow a raw GLSL function with a mandatory CPU twin for missing features.

## 9. Smallest first step

The existing prototype is about 70 lines of throwaway Python for one file with three functions and one vector type.

1. Create a build-time package `shade`. Copy `compiler/syntax` at a pinned release with its MIT licence notice, or depend on it if step 0 below works.
2. Accept exactly the prototype's file: `f32`, `u32`, `bool`, `Vec3`, `let`, assignment, `if`, `for`, calls. Refuse everything else with file and line.
3. Write both GLSL 460 and GLSL ES 3.00 from one SIR.
4. Test: 10,000 inputs per function, CPU against WebGL 2 and a Vulkan compute shader.
5. Then move one real function: the GGX and brushed-steel code in `starship/web/app/glsl.blood`. Success means equal web pictures, the same frame time within noise, and the same function called by a CPU test.

Stop and reconsider if step 5 is hard to read without vector operators or needs more than a handful of raw GLSL functions.

## 10. Open questions and tests

| Question | Test |
|---|---|
| Step 0: can an outside package depend on package `blood` (`trust: .Compiler`)? | Minimal external project calling `blood.parse` at a release tag |
| Is translated code as fast as hand-written? | Port Retina-like direct light; pad, engines, orbit; 1 spp trace time |
| Does `spirv-opt` help or break anything? | Same shaders with none, `-O`, `-Os`; time and image difference |
| How much state crosses a reorder? | Vary the payload from 32 to 256 bytes under the engines |
| Do CPU and GPU agree in the dark engine bay? | Mean radiance at high sample count; also useful for Retina's unexplained 4 % |
| Will Blood get vector operators? | Follow #778; until then keep expressions short |

**Biggest uncertainty:** Blood itself. The parser's shape and the missing operators decide how pleasant this stays, and neither is stable.

## 11. Sources

Blood: [repository](https://github.com/anomalyco/blood), [#267](https://github.com/anomalyco/blood/issues/267), [#419](https://github.com/anomalyco/blood/issues/419), [#778](https://github.com/anomalyco/blood/issues/778), [#274](https://github.com/anomalyco/blood/pull/274). Files are named in the text.
Precedents: links in section 3; [rust-gpu changelog](https://github.com/Rust-GPU/rust-gpu/blob/main/CHANGELOG.md), [rust-gpu guide](https://github.com/Rust-GPU/rust-gpu/blob/main/docs/src/introduction.md), [exact toolchain, reported](https://docs.rs/crate/spirv-builder/0.10.0-alpha.1/source/README.md), [Slang SPIR-V](https://github.com/shader-slang/slang/blob/master/docs/user-guide/a2-01-spirv-target-specific.md), [Slang WGSL](https://github.com/shader-slang/slang/blob/master/docs/user-guide/a2-03-wgsl-target-specific.md), [Slang targets](https://github.com/shader-slang/slang/blob/master/docs/user-guide/09-targets.md).
Specifications: [SPIR-V 1.6](https://registry.khronos.org/SPIR-V/specs/unified1/SPIRV.html), [Vulkan environment for SPIR-V](https://docs.vulkan.org/spec/latest/appendices/spirvenv.html), [GLSL ES 3.00](https://registry.khronos.org/OpenGL/specs/es/3.0/GLSL_ES_Specification_3.00.pdf), [VK_EXT_ray_tracing_invocation_reorder](https://docs.vulkan.org/refpages/latest/refpages/source/VK_EXT_ray_tracing_invocation_reorder.html), [cooperative vector proposal](https://docs.vulkan.org/features/latest/features/proposals/VK_EXT_cooperative_vector.html).
Performance: [NVIDIA on reordering](https://developer.nvidia.com/blog/improve-shader-performance-and-in-game-frame-rates-with-shader-execution-reordering/), [LunarG on spirv-opt, reported](https://www.lunarg.com/reduce-spir-v-binary-file-sizes/), [Retina](https://github.com/BenGFly/retina) (local copy: `shaders.ps1`, `shaders/`, `README.md`).

Not found: a Slang against glslang compile-time comparison, a frame-time study of `spirv-opt`, and any published Blood-to-shader translator. The LuisaRender paper itself was not opened, only the LuisaCompute documentation.
