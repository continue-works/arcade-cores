# Clean ISC-licensed CMake build for headless multi-system ares Libretro core.
# Supports macOS (arm64/x86_64), Android (arm64-v8a with 16KB page alignment & BTI/PAC),
# iOS (W^X-safe interpreter mode via ARES_DISABLE_JIT), and Linux.

cmake_minimum_required(VERSION 3.28...4.5)

set(
  ARES_UPSTREAM
  "${CMAKE_CURRENT_SOURCE_DIR}/upstream"
  CACHE PATH "Path to upstream ares source tree"
)

if(NOT EXISTS "${ARES_UPSTREAM}/ares/CMakeLists.txt")
  message(FATAL_ERROR "ARES_UPSTREAM does not point to a valid ares source tree: ${ARES_UPSTREAM}")
endif()

set(CMAKE_INCLUDE_CURRENT_DIR FALSE)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
set(CMAKE_C_EXTENSIONS FALSE)
set(CMAKE_CXX_EXTENSIONS FALSE)
set(CMAKE_CXX_SCAN_FOR_MODULES OFF)

if(APPLE AND NOT IOS AND NOT ANDROID)
  if(NOT DEFINED ENV{MACOSX_DEPLOYMENT_TARGET})
    if(NOT DEFINED CMAKE_OSX_DEPLOYMENT_TARGET OR "${CMAKE_OSX_DEPLOYMENT_TARGET}" STREQUAL "")
      set(CMAKE_OSX_DEPLOYMENT_TARGET 11.0 CACHE STRING "macOS deployment target")
    endif()
  endif()
endif()

project(ares_libretro VERSION 148.0.0 LANGUAGES C CXX ASM)

# Standards & symbol visibility
set(CMAKE_C_STANDARD 17)
set(CMAKE_C_STANDARD_REQUIRED TRUE)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED TRUE)
set(CMAKE_C_VISIBILITY_PRESET hidden)
set(CMAKE_CXX_VISIBILITY_PRESET hidden)
set(CMAKE_VISIBILITY_INLINES_HIDDEN TRUE)

# Target OS flags (explicitly target-based so cross-compiling Android/iOS from macOS stays clean)
set(OS_MACOS FALSE)
set(OS_WINDOWS FALSE)
set(OS_LINUX FALSE)
set(OS_FREEBSD FALSE)
set(OS_OPENBSD FALSE)
set(OS_ANDROID FALSE)
set(OS_IOS FALSE)

if(ANDROID)
  set(OS_ANDROID TRUE)
elseif(IOS)
  set(OS_IOS TRUE)
elseif(APPLE)
  set(OS_MACOS TRUE)
elseif(WIN32)
  set(OS_WINDOWS TRUE)
elseif(CMAKE_SYSTEM_NAME STREQUAL "Linux")
  set(OS_LINUX TRUE)
elseif(CMAKE_SYSTEM_NAME STREQUAL "FreeBSD")
  set(OS_FREEBSD TRUE)
elseif(CMAKE_SYSTEM_NAME STREQUAL "OpenBSD")
  set(OS_OPENBSD TRUE)
endif()

# Build options
set(ENABLE_IPO OFF CACHE BOOL "Disable LTO for deterministic cross-platform builds")
set(ARES_BUILD_LOCAL OFF CACHE BOOL "Build portable binary (no -march=native)")
set(ARES_UNITY_CORES ON CACHE BOOL "Unity build each core for fast cold compile")
set(ARES_ENABLE_CHD ON CACHE BOOL "Enable CHD CD-ROM support via libchdr")
set(ARES_PROFILE_ACCURACY OFF CACHE BOOL "Use performance profile")
set(ARES_TREAT_NALL_AS_SYSTEM OFF CACHE BOOL "Skip nall compile test")
set(ARES_DISABLE_JIT ${OS_IOS} CACHE BOOL "Disable SLJIT/SH2 dynamic recompiler and all RWX/MAP_JIT mappings (required for iOS W^X)")
set(HOST_SOURCERY "" CACHE FILEPATH "Optional path to pre-built host sourcery binary when cross-compiling")

set(ARES_VERSION_OVERRIDE "v148" CACHE STRING "")
set(ARES_NAME "ares")
set(ARES_WEBSITE "ares-emu.net")
set(ARES_LEGAL_COPYRIGHT_SHORT "2004-2026 ares team, Near")

list(APPEND CMAKE_MODULE_PATH
  "${ARES_UPSTREAM}/cmake/common"
  "${ARES_UPSTREAM}/cmake/finders"
)
include("${ARES_UPSTREAM}/cmake/common/helpers_common.cmake")

function(ares_configure_executable target)
endfunction()

# Detect ARM64 / x86_64 targets for clean standard .S libco assembly
set(ARES_TARGET_IS_ARM64 FALSE)
set(ARES_TARGET_IS_X86_64 FALSE)
string(TOLOWER "${CMAKE_SYSTEM_PROCESSOR}" _proc_lower)
if(
  _proc_lower MATCHES "^(arm64|aarch64|arm64e)$"
  OR "${ANDROID_ABI}" STREQUAL "arm64-v8a"
  OR "${CMAKE_OSX_ARCHITECTURES}" MATCHES "arm64"
)
  set(ARES_TARGET_IS_ARM64 TRUE)
elseif(_proc_lower MATCHES "^(x86_64|amd64|x64)$")
  set(ARES_TARGET_IS_X86_64 TRUE)
endif()

if(OS_WINDOWS AND MSVC)
  add_compile_definitions(_WIN32_WINNT=0x0A00)
endif()

# Compiler flags (scoped by language so ASM never gets C/C++ options)
if(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  set(_common_flags
    -fno-strict-aliasing
    -fwrapv
    -Wno-deprecated-literal-operator
    -Wno-empty-body
    -Wno-switch
    -Wno-parentheses
    -Wno-unused
    -Wno-shorten-64-to-32
    -Wno-sign-compare
    -Wno-comma
    -Wno-deprecated-copy-with-user-provided-copy
    -Wno-deprecated-copy
    -Wno-anon-enum-enum-conversion
    -Wno-deprecated-copy-with-user-provided-dtor
    -Wno-deprecated-enum-float-conversion
    -ffunction-sections
    -fdata-sections
  )
  add_compile_options(
    "$<$<COMPILE_LANGUAGE:C>:${_common_flags}>"
    "$<$<COMPILE_LANGUAGE:CXX>:${_common_flags};-fno-char8_t;-Wno-delete-non-abstract-non-virtual-dtor>"
  )
  if(OS_ANDROID AND ARES_TARGET_IS_ARM64)
    add_compile_options(-mbranch-protection=standard)
  endif()
elseif(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
  add_compile_options(
    "$<$<COMPILE_LANGUAGE:C>:-fwrapv;-fno-strict-aliasing;-Wno-unused-result;-ffunction-sections;-fdata-sections>"
    "$<$<COMPILE_LANGUAGE:CXX>:-fwrapv;-fno-strict-aliasing;-fno-char8_t;-Wno-unused-result;-ffunction-sections;-fdata-sections>"
  )
endif()

# ---------------------------------------------------------------------------
# Configure-time minimal hardening patches (keeps upstream tree completely untouched)
# ---------------------------------------------------------------------------
set(ARES_PATCHED_INCLUDE "${CMAKE_BINARY_DIR}/patched_include")
set(ARES_PATCHED_ARES "${CMAKE_BINARY_DIR}/patched_ares")
file(MAKE_DIRECTORY
  "${ARES_PATCHED_INCLUDE}/ares"
  "${ARES_PATCHED_INCLUDE}/nall/recompiler/generic"
  "${ARES_PATCHED_ARES}"
)

# Patch 1: Synchronous video mode (ares::Video::Threaded = false) for low-latency mobile & desktop Libretro
file(READ "${ARES_UPSTREAM}/ares/ares/ares.hpp" _ares_hpp)
string(FIND "${_ares_hpp}" "static constexpr bool Threaded = true;" _threaded_pos)
if(_threaded_pos EQUAL -1)
  message(FATAL_ERROR "Failed to locate ares::Video::Threaded in upstream ares/ares.hpp")
endif()
string(REPLACE
  "static constexpr bool Threaded = true;"
  "static constexpr bool Threaded = false;"
  _ares_hpp_patched
  "${_ares_hpp}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/ares/ares.hpp" CONTENT "${_ares_hpp_patched}" @ONLY)

# Patch 2: iOS / W^X-safe recompiler disable guard in nall/recompiler/generic/generic.hpp
file(READ "${ARES_UPSTREAM}/nall/nall/recompiler/generic/generic.hpp" _generic_hpp)
set(_orig_supported "static constexpr bool supported = Architecture::amd64 | Architecture::arm64 | Architecture::ppc64 | Architecture::rv64;")
string(FIND "${_generic_hpp}" "${_orig_supported}" _supp_pos)
if(_supp_pos EQUAL -1)
  message(FATAL_ERROR "Failed to locate recompiler::generic::supported in upstream generic.hpp")
endif()
string(REPLACE
  "${_orig_supported}"
  "#if defined(ARES_DISABLE_JIT) || defined(PLATFORM_IOS)\n    static constexpr bool supported = 0;\n    #else\n    ${_orig_supported}\n    #endif"
  _generic_hpp_patched
  "${_generic_hpp}"
)
string(REPLACE
  "#include \"constants.hpp\""
  "#include <nall/recompiler/generic/constants.hpp>"
  _generic_hpp_patched
  "${_generic_hpp_patched}"
)
string(REPLACE
  "#include \"encoder-instructions.hpp\""
  "#include <nall/recompiler/generic/encoder-instructions.hpp>"
  _generic_hpp_patched
  "${_generic_hpp_patched}"
)
string(REPLACE
  "#include \"encoder-calls.hpp\""
  "#include <nall/recompiler/generic/encoder-calls.hpp>"
  _generic_hpp_patched
  "${_generic_hpp_patched}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/nall/recompiler/generic/generic.hpp" CONTENT "${_generic_hpp_patched}" @ONLY)

# Patch 3: Android/sandbox-safe null check for getpwuid() in nall/path.cpp
file(READ "${ARES_UPSTREAM}/nall/nall/path.cpp" _path_cpp)
string(FIND "${_path_cpp}" "string result = userinfo->pw_dir;" _pw_pos)
if(_pw_pos EQUAL -1)
  message(FATAL_ERROR "Failed to locate getpwuid dereference in upstream nall/path.cpp")
endif()
string(REPLACE
  "string result = userinfo->pw_dir;"
  "string result = (userinfo && userinfo->pw_dir) ? userinfo->pw_dir : \".\";"
  _path_cpp_patched
  "${_path_cpp}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/nall/path.cpp" CONTENT "${_path_cpp_patched}" @ONLY)

# Patch 4: W^X guard in nall/memory.cpp (no PROT_EXEC / MAP_JIT when ARES_DISABLE_JIT or PLATFORM_IOS)
file(READ "${ARES_UPSTREAM}/nall/nall/memory.cpp" _mem_cpp)
string(REPLACE
  "  if(executable) {\n    prot |= PROT_EXEC;\n    #if defined(PLATFORM_MACOS)\n    flags |= MAP_JIT;\n    #endif\n  }"
  "  #if !defined(ARES_DISABLE_JIT) && !defined(PLATFORM_IOS)\n  if(executable) {\n    prot |= PROT_EXEC;\n    #if defined(PLATFORM_MACOS)\n    flags |= MAP_JIT;\n    #endif\n  }\n  #else\n  (void)executable;\n  #endif"
  _mem_cpp_patched
  "${_mem_cpp}"
)
string(REPLACE
  "  if(executable) {\n    prot |= PROT_EXEC;\n  }"
  "  #if !defined(ARES_DISABLE_JIT) && !defined(PLATFORM_IOS)\n  if(executable) {\n    prot |= PROT_EXEC;\n  }\n  #else\n  (void)executable;\n  #endif"
  _mem_cpp_patched
  "${_mem_cpp_patched}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/nall/memory.cpp" CONTENT "${_mem_cpp_patched}" @ONLY)

# Patch 4b: W^X & iOS SDK guard in nall/memory.hpp (disable pthread_jit_write_protect_np when ARES_DISABLE_JIT or PLATFORM_IOS)
file(READ "${ARES_UPSTREAM}/nall/nall/memory.hpp" _mem_hpp)
string(REPLACE
  "#if defined(PLATFORM_MACOS)"
  "#if defined(PLATFORM_MACOS) && !defined(ARES_DISABLE_JIT) && !defined(PLATFORM_IOS)"
  _mem_hpp_patched
  "${_mem_hpp}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/nall/memory.hpp" CONTENT "${_mem_hpp_patched}" @ONLY)

# Patch 4c: Disable unused nall::library dlopen/dlsym on iOS for cleanest App Store static analysis
file(READ "${ARES_UPSTREAM}/nall/nall/dl.hpp" _dl_hpp)
string(REPLACE
  "#elif defined(PLATFORM_MACOS)"
  "#elif defined(PLATFORM_MACOS) && !defined(PLATFORM_IOS)"
  _dl_hpp_patched
  "${_dl_hpp}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/nall/dl.hpp" CONTENT "${_dl_hpp_patched}" @ONLY)

# Patch 5: Avoid 64 MiB static RWX BSS bloat across all targets in ares/memory/fixed-allocator.cpp
# (lazy mmap/VirtualAlloc only when SH2 recompiler is actually initialized on 32X)
file(READ "${ARES_UPSTREAM}/ares/ares/memory/fixed-allocator.cpp" _fa_cpp)
string(REPLACE
  "#if !defined(PLATFORM_MACOS)"
  "#if 0"
  _fa_cpp_patched
  "${_fa_cpp}"
)
string(REPLACE
  "_allocator.resize(fixedBufferSize, bump_allocator::executable, buffer);"
  "#if defined(ARES_DISABLE_JIT) || defined(PLATFORM_IOS)\n  _allocator.resize(0, 0, nullptr);\n  #else\n  _allocator.resize(fixedBufferSize, bump_allocator::executable, buffer);\n  #endif"
  _fa_cpp_patched
  "${_fa_cpp_patched}"
)
file(CONFIGURE OUTPUT "${ARES_PATCHED_ARES}/fixed-allocator.cpp" CONTENT "${_fa_cpp_patched}" @ONLY)

# Patch 6: Embed ISC Super Famicom Boards.bml (31 KB) as standalone fallback when Database/ is not adjacent
file(READ "${ARES_UPSTREAM}/mia/Database/Super Famicom Boards.bml" _sfc_bml_hex HEX)
string(REGEX REPLACE "([0-9a-f][0-9a-f])" "0x\\1," _sfc_bml_bytes "${_sfc_bml_hex}")
file(CONFIGURE OUTPUT "${ARES_PATCHED_INCLUDE}/mia_embedded_sfc_boards.hpp" CONTENT "#pragma once\n#include <cstddef>\n#include <cstdint>\nnamespace mia_embedded {\nstatic constexpr uint8_t kSuperFamicomBoardsBml[] = { ${_sfc_bml_bytes} };\nstatic constexpr size_t kSuperFamicomBoardsBmlSize = sizeof(kSuperFamicomBoardsBml);\n}\n" @ONLY)

# ---------------------------------------------------------------------------
# Clean permissive-only 8/16-bit & portable ares cores (ZERO GPL, ZERO NC)
# ---------------------------------------------------------------------------
set(
  ARES_CORES
  a26 a52 fc sfc sg ms md pce gb gba ws ng ngp msx cv myvision
  CACHE STRING "Clean permissive ares cores to compile into unified Libretro core"
)

# 1. Third-party permissive static libraries (sljit, ymfm, qon, tzxfile, libchdr)
add_subdirectory("${ARES_UPSTREAM}/thirdparty" "${CMAKE_BINARY_DIR}/thirdparty")

# 2. libco (ISC cooperative threading — clean .S assembly on ARM64 and x86_64)
if(ARES_TARGET_IS_ARM64)
  add_library(
    libco
    STATIC
    "${CMAKE_CURRENT_SOURCE_DIR}/libco_aarch64_wrap.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/libco_aarch64.S"
  )
  target_compile_definitions(libco PRIVATE LIBCO_MP)
  target_include_directories(
    libco
    PUBLIC
      "${ARES_UPSTREAM}"
      "${ARES_UPSTREAM}/libco"
  )
elseif(ARES_TARGET_IS_X86_64)
  add_library(
    libco
    STATIC
    "${CMAKE_CURRENT_SOURCE_DIR}/libco_x86_64_wrap.c"
    "${CMAKE_CURRENT_SOURCE_DIR}/libco_x86_64.S"
  )
  target_compile_definitions(libco PRIVATE LIBCO_MP)
  target_include_directories(
    libco
    PUBLIC
      "${ARES_UPSTREAM}"
      "${ARES_UPSTREAM}/libco"
  )
else()
  add_subdirectory("${ARES_UPSTREAM}/libco" "${CMAKE_BINARY_DIR}/libco")
endif()

# 3. nall headers + runtime (excluding nall/main.cpp which references nall::main)
add_library(nall-headers INTERFACE)
add_library(ares::nall::headers ALIAS nall-headers)
if(ARES_ENABLE_CHD)
  target_compile_definitions(nall-headers INTERFACE ARES_ENABLE_CHD)
endif()
if(ARES_DISABLE_JIT)
  target_compile_definitions(nall-headers INTERFACE ARES_DISABLE_JIT)
endif()
if(OS_IOS)
  target_compile_definitions(nall-headers INTERFACE PLATFORM_IOS)
endif()
target_compile_definitions(
  nall-headers
  INTERFACE
    $<$<CONFIG:Debug>:BUILD_DEBUG>
    $<$<CONFIG:Release>:BUILD_RELEASE>
    $<$<CONFIG:RelWithDebInfo>:BUILD_RELEASE>
    $<$<CONFIG:MinSizeRel>:BUILD_MINIFIED>
)
target_include_directories(
  nall-headers
  BEFORE INTERFACE
    "${ARES_PATCHED_INCLUDE}"
)
target_include_directories(
  nall-headers
  INTERFACE
    "${ARES_UPSTREAM}/nall"
)
target_link_libraries(nall-headers INTERFACE sljit $<$<BOOL:${ARES_ENABLE_CHD}>:chdr-static>)

add_library(
  nall-runtime
  STATIC
  "${ARES_UPSTREAM}/nall/nall/nall.cpp"
  "${ARES_UPSTREAM}/nall/nall/sljitAllocator.cpp"
)
target_link_libraries(nall-runtime PUBLIC ares::nall::headers)
if(NOT OS_WINDOWS)
  find_package(Threads REQUIRED)
  target_link_libraries(nall-runtime PRIVATE Threads::Threads)
else()
  target_link_libraries(nall-runtime PRIVATE ws2_32 advapi32 shell32 ole32 uuid)
endif()
if(OS_MACOS OR OS_IOS)
  target_link_libraries(nall-runtime PRIVATE "-framework CoreFoundation")
endif()

# Build or import host sourcery tool for generating ares/ares/resource/resource.{cpp,hpp}
if(HOST_SOURCERY)
  add_executable(sourcery IMPORTED GLOBAL)
  set_target_properties(sourcery PROPERTIES IMPORTED_LOCATION "${HOST_SOURCERY}")
elseif(CMAKE_CROSSCOMPILING)
  message(FATAL_ERROR "Cross-compiling requires -DHOST_SOURCERY=/path/to/host/sourcery")
else()
  add_executable(
    sourcery
    "${ARES_UPSTREAM}/tools/sourcery/sourcery.cpp"
    "${ARES_UPSTREAM}/nall/nall/main.cpp"
  )
  target_include_directories(sourcery PRIVATE "${ARES_UPSTREAM}")
  target_link_libraries(sourcery PRIVATE nall-runtime)
endif()

# 4. Headless ares core library
add_subdirectory("${ARES_UPSTREAM}/ares" "${CMAKE_BINARY_DIR}/ares")
target_include_directories(ares BEFORE PRIVATE "${ARES_PATCHED_INCLUDE}" "${CMAKE_BINARY_DIR}/ares")
target_include_directories(ares PRIVATE "${ARES_UPSTREAM}/ares")
target_include_directories(ares BEFORE INTERFACE "${ARES_PATCHED_INCLUDE}")

# Swap in patched fixed-allocator.cpp (eliminates 64 MiB static RWX BSS on Android/iOS)
get_target_property(_ares_srcs ares SOURCES)
list(REMOVE_ITEM _ares_srcs "ares/memory/fixed-allocator.cpp" "${ARES_UPSTREAM}/ares/ares/memory/fixed-allocator.cpp")
list(APPEND _ares_srcs "${ARES_PATCHED_ARES}/fixed-allocator.cpp")
set_target_properties(ares PROPERTIES SOURCES "${_ares_srcs}")

# 5. Clean headless mia library (ZERO proprietary manufacturer ROMs; MIT SameBoy GB/GBC boot ROMs + ISC clean-room SPC700 IPL)
add_library(mia-headless STATIC "${CMAKE_CURRENT_SOURCE_DIR}/mia_headless.cpp")
target_include_directories(
  mia-headless
  BEFORE PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/clean_include"
    "${ARES_PATCHED_INCLUDE}"
)
target_include_directories(
  mia-headless
  PRIVATE
    "${ARES_UPSTREAM}"
    "${ARES_UPSTREAM}/thirdparty"
)
target_link_libraries(
  mia-headless
  PRIVATE
    ares::ares
    ares::nall::headers
    tzxfile
    $<$<BOOL:${ARES_ENABLE_CHD}>:chdr-static>
)
if(ARES_ENABLE_CHD)
  target_compile_definitions(mia-headless PUBLIC ARES_ENABLE_CHD)
endif()

# 6. Unified Libretro shared library
set(_libretro_sources "${CMAKE_CURRENT_SOURCE_DIR}/ares_libretro.cpp")
if(OS_WINDOWS)
  list(APPEND _libretro_sources "${CMAKE_CURRENT_SOURCE_DIR}/ares_libretro.def")
endif()
add_library(ares_libretro SHARED ${_libretro_sources})
set(_output_name "ares_libretro")
if(OS_ANDROID)
  set(_output_name "ares_libretro_android")
endif()
set_target_properties(
  ares_libretro
  PROPERTIES
    PREFIX ""
    OUTPUT_NAME "${_output_name}"
)
target_include_directories(
  ares_libretro
  BEFORE PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/clean_include"
    "${ARES_PATCHED_INCLUDE}"
)
target_include_directories(
  ares_libretro
  PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}"
    "${ARES_UPSTREAM}"
    "${ARES_UPSTREAM}/thirdparty"
)
target_link_libraries(
  ares_libretro
  PRIVATE
    ares::ares
    mia-headless
    nall-runtime
    libco
    sljit
    ymfm
    qon
    tzxfile
    $<$<BOOL:${ARES_ENABLE_CHD}>:chdr-static>
    $<$<NOT:$<BOOL:${OS_WINDOWS}>>:Threads::Threads>
)
if(OS_MACOS)
  target_link_libraries(ares_libretro PRIVATE "-framework CoreFoundation")
  target_link_options(ares_libretro PRIVATE -Wl,-dead_strip -Wl,-exported_symbol,_retro_*)
elseif(OS_IOS)
  set_target_properties(
    ares_libretro
    PROPERTIES
      OUTPUT_NAME "ares"
      INSTALL_NAME_DIR "@rpath"
      BUILD_WITH_INSTALL_NAME_DIR TRUE
  )
  target_link_libraries(ares_libretro PRIVATE "-framework CoreFoundation")
  target_link_options(
    ares_libretro
    PRIVATE
      -Wl,-dead_strip
      -Wl,-exported_symbol,_retro_*
      -Wl,-install_name,@rpath/ares.dylib
  )
elseif(OS_ANDROID)
  target_link_libraries(ares_libretro PRIVATE m dl)
  target_link_options(
    ares_libretro
    PRIVATE
      -Wl,--gc-sections
      -Wl,-z,max-page-size=16384
      -Wl,--exclude-libs,ALL
  )
elseif(OS_LINUX OR OS_FREEBSD OR OS_OPENBSD)
  target_link_libraries(ares_libretro PRIVATE m dl)
  target_link_options(
    ares_libretro
    PRIVATE
      -Wl,--gc-sections
      "-Wl,--version-script=${CMAKE_CURRENT_SOURCE_DIR}/ares_libretro.map"
  )
elseif(OS_WINDOWS)
  target_link_libraries(ares_libretro PRIVATE ws2_32 kernel32 user32 gdi32 shell32 shlwapi ole32 advapi32 uuid)
  target_link_options(
    ares_libretro
    PRIVATE
      -Wl,--gc-sections
      $<$<CONFIG:Release,MinSizeRel>:-Wl,-s>
  )
endif()
