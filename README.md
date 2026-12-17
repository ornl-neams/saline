# Thermophysical Properties
This project provides an interface for thermophysical properties used in molten salt systems.

All properties are evualted as saturated liquid.

 Data derivation is described in:

 Henderson, Shane, Agca, Can, McMurray, Jake W., and Lefebvre, Robert Alexander. Saline: An API for Thermophysical Properties.
 United States: N. p., 2021.

 Units:
  - Conductivity  - Watts per Meter-Kelvin (W/m K)
  - Pressure      - Kilopascal (kPa)
  - Temperature   - Kelvin (K)
  - Enthalpy      - Joule per mole (J/mole)
  - Viscosity     - Centipoise (cP) or milli Newton-second per square Meter (mN.s/m^2)
  - Specific Heat - Joules per Kelvin Mole (J/K mole)
  - Density       - Grams per Cubic Centimeter (g/cc)

## Design
The [`Thermophysical_Properties`](./src/thermophysical_properties.hh) class wraps a [`Data_Store`](./src/data_store.hh) instance.

The `Data_Store` interface provides an integration point for data and the data format and type (e.g.,CSV vs HDF5, functional vs tabular).

The Data_Store has a convenience class `View` to insulate Data_Store access.


>Note:: Pressure parameters are ignored, currently.


>Note:: Current data integrated is incorporated via the [`Default_Data_Store`](./src/default_data_store.hh)

## Basic Usage
```

    std::string file_path = "path/to/Molten_Salt_Thermophysical_Properties.csv";
    saline::Default_Data_Store ds = saline::Default_Data_Store();
    ds.load(file_path);
    if(ds.size() <= 0)
    {
        std::runtime_error("Failed to load data");
    }
    saline::Thermophysical_Properties tp = saline::Thermophysical_Properties();
    if(!tp.initialize(&ds))
    {
        std::runtime_error("Failed to initialize Thermophysical_Properties");
    }
    if(!tp.setComposition({"LiF","NaF","KF"},{0.465,0.115,0.42}))
    {
        std::runtime_error("Failed to load required salt");
    }
    double temperature = 900 // kelvin
    // Density demonstrated check thermophysical_properties.hh for other interfaces
    std::cout << tp.rho(900) << std::endl;

    return 0;
```

# Getting Started
For individuals wanting to compile the code from source, below are the tested requirements and configurations.

## Requirements
* C++17-capable compiler
* CMake 3.28 or newer
* Git 2.15+ (Recommended)

## Configuration and Compilation
### Windows Presets (Recommended)

Run these commands from the repository root in PowerShell. Install Visual Studio
2022 (the Build Tools edition is sufficient) with the **Desktop development with
C++** workload and a Windows SDK, plus CMake 3.28+ and Git. These presets select
the x64 VS 2022 toolchain explicitly, even if a newer Visual Studio is installed;
no developer-shell activation or Ninja installation is needed.

Initialize the bundled dependency, then configure, build, and test:

```powershell
git submodule update --init --recursive
cmake --workflow --preset win-release
```

The workflow is equivalent to these individual commands:

```powershell
cmake --preset win-release
cmake --build --preset win-release
ctest --preset win-release
```

Use `win-debug` for the corresponding Debug workflow. A `win-relwithdebinfo`
configure/build/test preset is also available. Each `win-*` preset has its own
`build/<preset>` directory, so existing builds elsewhere are left alone.
The native presets enable C++ tests and DLL exports and disable the optional
Python and Fortran bindings. Install the native Release build with:

```powershell
cmake --install build/win-release --config Release --component saline_native
```

The default install prefix is `install/win-release`. Tests include installing
and relocating the native library, then compiling and running a separate consumer.
GoogleTest is downloaded during initial configuration unless already installed.

#### Python Wheel

The `win-python-release` preset additionally builds and tests the Python wheel.
Use a 64-bit CPython installation with its development headers and libraries.
One-time environment setup:

```powershell
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install cmake==3.31.6 build swig
```

For subsequent builds, activate the environment and run:

```powershell
. .\.venv\Scripts\Activate.ps1
cmake --workflow --preset win-python-release
```

CMake 3.31.6 is a verified stable version, not an additional project minimum.
The locally installed CMake 4.4.0-rc3 failed stable-ABI Python discovery even with
the required development files present. Installing CMake in `.venv` avoids changing
the system installation. Native-only builds also passed with that release candidate.
If changing CMake versions or Python environments in an existing build directory,
run `cmake --preset win-python-release --fresh` before rerunning the workflow.

Wheels are written to `build/win-python-release/src/python/dist/Release/`.
CTest installs the wheel in a separate temporary environment before testing it.
Fortran remains disabled; the explicit `win-ifort-*` presets still require an
Intel Fortran installation and its initialized compiler environment. Those presets
also enable Python by default. Windows Fortran builds have not been verified here.

The same workflow commands can be used by CI after provisioning these tools.
The current Windows CI job has not yet been migrated; adopting
`win-python-release` also requires updating its install and wheel-repair input
paths from `build/` to `build/win-python-release/`. Wheel repair and release
publishing remain separate from the local build workflow.

### Other Configurations

The Paths used below, `$HOME/saline` and `$HOME/saline/build`, are totally arbitrary. Feel free to chose paths that work for your workflow.

* Obtain local copy of source code
  * Decide on an appropriate source location, e.g. `export saline_src=$HOME/saline`
  * Decide on an appropriate build location, e.g. `export saline_bld=${saline_src}/build`
  * Via https:
    * Clone saline `https://code.ornl.gov/neams/saline.git ${saline_src}`
  * Via ssh (Requires a user account on code.ornl.gov)
    * [Setup ssh access](https://docs.gitlab.com/ee/user/ssh.html) (if not already completed)
      * Generate ssh key
      * Save ssh key to Gitlab profile [code.ornl.gov](https://code.ornl.gov/-/profile/keys)
    * Clone saline `git clone git@code.ornl.gov:NEAMS/saline.git ${saline_src}`
* Configure and build:
  * Linux/Macos:
  ```
    cmake \
      -DBUILD_SHARED_LIBS:BOOL=ON \
      -DCMAKE_BUILD_TYPE:STRING=RELEASE \
      -Dsaline_ENABLE_tests:BOOL=ON \
      -S ${saline_src} \
      -B ${saline_bld}
    cmake --build ${saline_bld}
  ```
  * Additional Saline specific configuration options will be covered as they are added.
* Run tests using `ctest --test-dir ${saline_bld}`
  * A satisfactory build should yield test results like this (total number of tests may change at any time)
  ```
  100% tests passed, 0 tests failed out of 18

  Total Test time (real) =   0.46 sec
  ```
  >Note:: Testing is enabled by default and has a dependency on[googletest](https://github.com/google/googletest).
  Cmake resolves this dependency at configuration time using [FetchContent](https://cmake.org/cmake/help/v3.16/module/FetchContent.html).

  The option `-Dsaline_ENABLE_tests:BOOL=OFF` will disable testing if desired.

### Installing and Using the Native Library

After building, install the native library, public headers, and CMake package:

```sh
cmake --install "${saline_bld}" --prefix /path/to/saline-install \
  --component saline_native --config Release
```

The `saline_native` component can be installed without building a Python wheel.
An install without `--component` continues to install all enabled components.

In a separate CMake project:

```cmake
find_package(saline 0.4.0 CONFIG REQUIRED)
add_executable(my_application main.cc)
target_link_libraries(my_application PRIVATE saline::saline)
```

Configure that project with `-DCMAKE_PREFIX_PATH=/path/to/saline-install`.
The target supplies the include directories and C++17 requirement. Both
`#include <saline/thermophysical_properties.hh>` and the existing unqualified
`#include <thermophysical_properties.hh>` style are supported. Package files
remain in `<prefix>/cmake`, and the existing `AnyNewerVersion` version matching
policy is retained.

When Saline was built with Fortran support, a consumer that enables Fortran can
link to `saline::fortran`. This target links the native library and supplies the
installed `.f90` interface sources for compilation with the consumer's own
compiler. GNU Fortran consumers need `-ffree-line-length-none` for these sources,
as in the existing build presets.

With tests enabled, `saline_installed_consumer` installs the native component
into a private staging directory, moves it, and builds/runs separate C++ and
(when enabled) Fortran consumers against that relocated installation:

```sh
ctest --test-dir "${saline_bld}" -C Release -R saline_installed_consumer \
  --output-on-failure
```

### Language Extension

Wrappers are generated for the [`Thermophysical_Properties`](./src/thermophysical_properties.hh) and the [`Default_Data_Store`](./src/default_data_store.hh) classes.

An experimental feature [`r_kister_data_store`](./src/r_kister_data_store.hh) is also wrapped, but casual users are discouraged from using this feature at this time.

#### Enabling Fortran Support

Fortran wrappers are currently generated during the development cycle. Unfortunately this process is not public at this time.

The Fortran compiler must be 2003 compliant and support the ISO_C_BINDINGS.

To enable Fortran, pass the option `-Dsaline_ENABLE_Fortran:BOOL=ON` as in:
```
    cmake \
      -DBUILD_SHARED_LIBS:BOOL=ON \
      -DCMAKE_BUILD_TYPE:STRING=RELEASE \
      -Dsaline_ENABLE_tests:BOOL=ON \
      -Dsaline_ENABLE_Fortran:BOOL=ON \
      -S ${saline_src} \
      -B ${saline_bld}
```

#### Enabling Python Support

Python Wrappers are generated using [SWIG-4.2.1](https://www.swig.org/download.html).

In principal earlier versions of SWIG may be used with a few constraints. Python versions 3.9 and later require SWIG version greater than 4.1.0.

CMake uses the selected Python interpreter and its stable-ABI development headers
to compile the extension. Wheel creation additionally needs the `build` package;
the `scikit-build-core>=0.10` backend is installed in a temporary, isolated build
environment. Python tests need virtual-environment support (`venv`/`ensurepip`).
Dependencies may be installed via pip or conda/mamba.

For convenience, user's can utilize conda and this [environment yaml](./ci/build_env.yml) to get started. Not all packages listed therein are required simply for building.

To enable Python, pass the option `-Dsaline_ENABLE_Python:BOOL=ON` as in:
```
    cmake \
      -DBUILD_SHARED_LIBS:BOOL=ON \
      -DCMAKE_BUILD_TYPE:STRING=RELEASE \
      -Dsaline_ENABLE_tests:BOOL=ON \
      -Dsaline_ENABLE_Python:BOOL=ON \
      -S ${saline_src} \
      -B ${saline_bld}
    cmake --build ${saline_bld}
```

With tests enabled, a normal build also prepares the wheel used by Python tests.
To build a wheel explicitly (including when tests are disabled):

```sh
cmake --build "${saline_bld}" --target SalinePy_wheel --config Release
```

Single-configuration generators place wheels at
`${saline_bld}/src/python/dist/salinepy*.whl`. Multi-configuration generators such
as Visual Studio, Xcode, and Ninja Multi-Config use
`${saline_bld}/src/python/dist/Release/salinepy*.whl` (or `Debug`, etc.). Each
configuration has its own packaging cache. Windows Debug builds require a
compatible Python debug runtime/toolchain.

The `SalinePy` target builds the extension without assembling a wheel. CMake's
`Python_add_library(... USE_SABI 3.8 WITH_SOABI)` manages compilation, Python
linkage, and extension naming. It links the CMake-built core objects, honoring
the selected toolchain, configuration, SDK, and optional HDF5 support.

`SalinePy_wheel` uses scikit-build-core to assemble that already-built extension
and the generated `SalinePy.py` proxy into a `cp38-abi3` wheel. Its packaging-only
CMake project performs no compilation. Package metadata lives in
`src/python/pyproject.toml.in`, with the version supplied by the CMake project.

SWIG reruns when its interface or public headers change; CMake recompiles and
relinks the extension as needed, and wheels rebuild when their inputs change.
Wheel creation does not install SalinePy into the active Python environment.
CTest installs the wheel into
a temporary virtual environment and runs the Python functional tests there.
For an explicit local installation, use `python -m pip install /path/to/wheel.whl`.

The `saline_python` install component copies a built wheel into
`<prefix>/include/saline/python/dist`. If no wheel has been built, native
installation can still proceed.

On macOS, use `CMAKE_OSX_DEPLOYMENT_TARGET` to set the minimum supported OS for
both the native objects and wheel. Without an explicit target, the wheel uses
the build host's OS version.

Locally built wheels are suitable for the build machine or a substantially
similar environment. Release CI repairs and smoke-tests wheels for distribution
through the project's Python package registry (see below).

See [Python package](./src/python/README.md) for a simple usage pattern.

#### Additional Languages

Wrappers are added on an as needed basis. Thanks to [SWIG](https://www.swig.org) this process is relatively painless. Different languages have different requirements though, so mileage varies.

## Publishing a Release

Stable releases are published automatically by GitLab CI when a `vX.Y.Z` tag is
pushed to this project. The tag version must match `project(saline VERSION ...)`
in `CMakeLists.txt`, which also supplies the library and Python package versions.
Prerelease tags and tags without the `v` prefix fail release validation.

1. Update the CMake project version and merge the release commit.
2. Tag that commit and push the tag. For example, for version `0.4.1`:
   ```sh
   git tag -a v0.4.1 -m "Release 0.4.1"
   git push origin v0.4.1
   ```
3. Monitor the tag pipeline. Version validation runs first, followed by automatic
   Linux x86_64, Windows x86_64, and macOS arm64 builds and tests. Each build repairs
   its Python wheels and installs/imports them in a clean virtual environment.
4. Once all three builds pass, `publish_generic` and `publish_python` publish to
   this project's Generic and PyPI registries. Find them under **Deploy > Package
   registry** in GitLab. Branch and merge request pipelines do not publish.

The CI environments are:

| Job | Image or runner environment |
| --- | --- |
| `validate_release` | Official `python:3.12-bookworm`; standard library only |
| `publish_generic` | Official `python:3.12-bookworm`; includes Python, curl, and CA certificates |
| `publish_python` | Official `python:3.12-bookworm`; installs `twine==6.2.0` with pip |
| `build_linux` | Custom `saline_img` image pinned by digest in `.gitlab-ci.yml` |
| `build_macos` | Existing macOS runner and its configured Python environment |
| `build_windows` | Existing Windows runner and its configured Python environment |

The Docker runner needs access to Docker Hub for the official Python image and
PyPI for Twine and its dependencies. The full Bookworm image supplies curl;
the slim image is not used.

Uploads authenticate with
GitLab's automatically supplied `CI_JOB_TOKEN`; no `CODE_DEPLOY` or
`CODE_DEPLOY_TOKEN` variables are needed. The project package registry must be
enabled and permit the tag pipeline's user to publish. Configure protected `v*`
tags in GitLab to control who can trigger releases, and ensure the platform
runners are available to those tags.

Generic package URLs retain the existing platform package names, with the version
from the tag and no `v` prefix:

```text
https://code.ornl.gov/api/v4/projects/10738/packages/generic/linux/0.4.1/linux_x86.tar.gz
https://code.ornl.gov/api/v4/projects/10738/packages/generic/windows/0.4.1/windows_x86.tar.gz
https://code.ornl.gov/api/v4/projects/10738/packages/generic/macos/0.4.1/darwin_arm.tar.gz
```

For example, download and extract the Linux archive:

```sh
curl --fail --location --output linux_x86.tar.gz \
  https://code.ornl.gov/api/v4/projects/10738/packages/generic/linux/0.4.1/linux_x86.tar.gz
tar -xzf linux_x86.tar.gz
```

Install the Python package from the project registry:

```sh
python -m pip install --index-url \
  https://code.ornl.gov/api/v4/projects/10738/packages/pypi/simple \
  SalinePy==0.4.1
```

For private registry access, configure credentials (for example in `~/.netrc`)
using a token with package read access. CI derives the destination from
`CI_API_V4_URL` and `CI_PROJECT_ID`, so forks publish to their own project.

### Recovering a Failed Publication

Uploads use `curl` and `twine` directly. They stop on errors and do not skip or
compare existing registry files. Publication is not atomic across files or
registries, so a failed job may have uploaded some files successfully.

- If nothing was uploaded, fix the cause and retry the failed publish job.
- If some files were uploaded, inspect the registry before retrying. For a release
  that has not been distributed, remove the partially uploaded packages for that
  version, then retry the failed job with its original build artifacts (available
  for one week). The Generic and Python publish jobs are independent; only clean
  up the packages belonging to the job being retried.
- If the release is already in use or its contents need changing, bump the CMake
  version and publish a new tag instead.

Do not blindly retry a partial upload: Python uploads may reject existing files,
and Generic uploads may create duplicates depending on the registry settings.

Release helper checks can be run locally without registry credentials:

```sh
python3 -m unittest discover -s ci -p 'test_release.py'
CI_COMMIT_TAG=v0.4.0 python3 ci/release.py  # use the current CMake version
```

# Contributions

At this time the main development repository is protected. External users should direct comments, questions, and suggestions to mstdb@ornl.gov.
