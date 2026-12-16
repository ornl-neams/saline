#This file uses generator expression from CMake to set up all the paths and
#files. The general framework would work for manual use but the expression would
# need to be replaced with equivalent values.

from setuptools import Extension, setup
import os
import shlex

def cmake_list(value):
    return [item for item in value.split(";") if item]

# read the contents of your README file
from pathlib import Path
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text()

incl_dirs = cmake_list(r"""$<TARGET_PROPERTY:saline-cpp,INCLUDE_DIRECTORIES>;@Python_INCLUDE_DIRS@""")
compile_args = shlex.split(r"""@CMAKE_CXX_FLAGS@ @python_config_flags@""", posix=os.name != "nt")
if "$<CONFIG:Debug>" == "1":
    # Override the optimization/NDEBUG defaults inherited from the Python build.
    compile_args = (["/Od", "/UNDEBUG"] if os.name == "nt" else ["-O0", "-UNDEBUG"]) + compile_args
compile_args += cmake_list(r"""$<TARGET_PROPERTY:saline-cpp,COMPILE_OPTIONS>""")
compile_args.append("/std:c++17" if os.name == "nt" else "-std=c++17")
link_args = shlex.split(r"""@CMAKE_MODULE_LINKER_FLAGS@ @python_config_link_flags@""", posix=os.name != "nt")
if os.name != "nt":
    link_args += shlex.split(r"""@CMAKE_CXX_FLAGS@ @python_config_flags@""")
definitions = [tuple(item.split("=", 1)) if "=" in item else (item, None)
               for item in cmake_list(r"""$<TARGET_PROPERTY:saline-cpp,COMPILE_DEFINITIONS>""")]

ext_mod = Extension("_SalinePy",
        #Source files for wheel
        sources            = ["SalinePy_wrap.cxx"],
        #Header files for the Saline C++ code
        include_dirs       = incl_dirs,
        extra_compile_args = compile_args,
        extra_link_args    = link_args,
        define_macros      = definitions,
        extra_objects      = cmake_list(r"""@python_extra_objects@"""),
        libraries          = cmake_list(r"""@python_libraries@"""),
        py_limited_api   = True,
        )

setup(
        name            = "SalinePy",
        version         = "$<TARGET_PROPERTY:saline,VERSION>",
        python_requires = ">=3.8, <4",
        py_modules      = ["SalinePy"],
        author          = "Shane C. Henderson",
        author_email    = "hendersonsc@ornl",
        url             = "https://code.ornl.gov/NEAMS/saline",
        long_description= long_description,
        long_description_content_type="text/markdown",
        ext_modules     = [ext_mod],
        options         = {"build_ext": {"debug": os.name == "nt" and "$<CONFIG:Debug>" == "1"}},
        license_files   = ["LICENSE"],
    )
