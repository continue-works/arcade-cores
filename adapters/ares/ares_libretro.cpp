/*
 * Clean ISC-licensed Libretro C ABI bridge for headless ares.
 * Copyright (c) 2026 Continue Arcade contributors.
 *
 * Permission to use, copy, modify, and/or distribute this software for any
 * purpose with or without fee is hereby granted, provided that the above
 * copyright notice and this permission notice appear in all copies.
 *
 * THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
 * WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
 * MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
 * ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
 * WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
 * ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
 * OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
 */

#include "libretro.h"

#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#if defined(_WIN32)
  #ifndef NOMINMAX
    #define NOMINMAX
  #endif
  #ifndef WIN32_LEAN_AND_MEAN
    #define WIN32_LEAN_AND_MEAN
  #endif
  #include <io.h>
  #include <windows.h>
#else
  #include <dlfcn.h>
  #include <unistd.h>
#endif
#include <memory>
#include <string>
#include <vector>

#define MIA_LIBRARY
#include <ares/ares.hpp>
#include <mia/mia.hpp>

static_assert(!ares::Video::Threaded, "ares_libretro requires synchronous video mode (ares::Video::Threaded == false)");

// Forward declarations of compiled ares core entrypoints
#ifdef CORE_FC
namespace ares::Famicom {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_SFC
namespace ares::SuperFamicom {
  auto load(Node::System& node, string name) -> bool;
  auto option(string name, string value) -> bool;
}
#endif
#ifdef CORE_MD
namespace ares::MegaDrive {
  auto load(Node::System& node, string name) -> bool;
  auto option(string name, string value) -> bool;
}
#endif
#ifdef CORE_MS
namespace ares::MasterSystem {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_SG
namespace ares::SG1000 {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_PCE
namespace ares::PCEngine {
  auto load(Node::System& node, string name) -> bool;
  auto option(string name, string value) -> bool;
}
#endif
#ifdef CORE_GB
namespace ares::GameBoy {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_GBA
namespace ares::GameBoyAdvance {
  auto load(Node::System& node, string name) -> bool;
  auto option(string name, string value) -> bool;
}
#endif
#ifdef CORE_WS
namespace ares::WonderSwan {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_NGP
namespace ares::NeoGeoPocket {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_NG
namespace ares::NeoGeo {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_A26
namespace ares::Atari2600 {
  auto load(Node::System& node, string name) -> bool;
  auto option(string name, string value) -> bool;
}
#endif
#ifdef CORE_A52
namespace ares::Atari5200 {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_CV
namespace ares::ColecoVision {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_MSX
namespace ares::MSX {
  auto load(Node::System& node, string name) -> bool;
}
#endif
#ifdef CORE_MYVISION
namespace ares::MyVision {
  auto load(Node::System& node, string name) -> bool;
}
#endif

namespace {

constexpr double kOutputSampleRate = 48000.0;
constexpr uint32_t kStateMagic = 0x52415341u; // "ASAR"
constexpr uint32_t kStateVersion = 1u;

enum class SystemKind {
  Unknown,
  FC,
  SFC,
  MD,
  MCD,
  M32X,
  MS,
  GG,
  SG,
  PCE,
  SGX,
  PCECD,
  GB,
  GBC,
  GBA,
  WS,
  WSC,
  NGP,
  NGPC,
  NG,
  A26,
  A52,
  CV,
  MSX,
  MSX2,
  MyVision,
};

struct StreamStateAccessor : ares::Core::Audio::Stream {
  static_assert(std::is_trivially_copyable_v<nall::DSP::IIR::OnePole>);
  static_assert(std::is_trivially_copyable_v<nall::DSP::IIR::Biquad>);

  auto serializeDsp(serializer& s) -> void {
    u32 count = (u32)_channels.size();
    s(count);
    if(count != _channels.size()) return;
    for(auto& ch : _channels) {
      u32 fcount = (u32)ch.filters.size();
      s(fcount);
      if(fcount == ch.filters.size()) {
        for(auto& f : ch.filters) {
          static_assert(std::is_trivially_copyable_v<Filter>);
          u8 raw[sizeof(Filter)];
          if(s.writing()) std::memcpy(raw, &f, sizeof(Filter));
          s(raw);
          if(s.reading()) std::memcpy(&f, raw, sizeof(Filter));
        }
      }
      u32 ncount = (u32)ch.nyquist.size();
      s(ncount);
      if(ncount == ch.nyquist.size()) {
        for(auto& b : ch.nyquist) {
          u8 raw[sizeof(nall::DSP::IIR::Biquad)];
          if(s.writing()) std::memcpy(raw, &b, sizeof(b));
          s(raw);
          if(s.reading()) std::memcpy(&b, raw, sizeof(b));
        }
      }
      ch.resampler.serialize(s);
    }
  }
};

struct StateHeader {
  uint32_t magic;
  uint32_t version;
  uint32_t corePayloadSize;
  uint32_t dspPayloadSize;
};

// Libretro callbacks
retro_environment_t envCb = nullptr;
retro_video_refresh_t videoCb = nullptr;
retro_audio_sample_t audioCb = nullptr;
retro_audio_sample_batch_t audioBatchCb = nullptr;
retro_input_poll_t inputPollCb = nullptr;
retro_input_state_t inputStateCb = nullptr;
retro_log_printf_t logCb = nullptr;

std::string gSystemDirectory;
std::string gSaveDirectory;

void logMsg(enum retro_log_level level, const char* fmt, ...) {
  char buf[1024];
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(buf, sizeof(buf), fmt, ap);
  va_end(ap);
  if(logCb) {
    logCb(level, "[ares] %s\n", buf);
  }
}

std::string getCoreOption(const char* key, const char* fallback) {
  if(!envCb) return fallback;
  struct retro_variable var{key, nullptr};
  if(envCb(RETRO_ENVIRONMENT_GET_VARIABLE, &var) && var.value && var.value[0] != '\0') {
    return std::string(var.value);
  }
  return fallback;
}

static const struct retro_core_option_v2_category kOptionCategories[] = {
  {"system", "System", "System selection, region, and hardware configuration."},
  {"video", "Video", "Overscan and color emulation settings."},
  {"input", "Input", "Controller type preferences."},
  {nullptr, nullptr, nullptr},
};

static const struct retro_core_option_v2_definition kOptionDefsV2[] = {
  {
    "ares_system",
    "Emulated System",
    "Emulated System",
    "Select system manually or detect automatically from file extension and ROM header.",
    "Select system manually or detect automatically.",
    "system",
    {
      {"auto", "Auto-detect"},
      {"fc", "NES / Famicom"},
      {"sfc", "SNES / Super Famicom"},
      {"md", "Sega Mega Drive / Genesis"},
      {"mcd", "Sega Mega CD / Sega CD"},
      {"m32x", "Sega 32X"},
      {"ms", "Sega Master System"},
      {"gg", "Sega Game Gear"},
      {"sg", "Sega SG-1000"},
      {"pce", "PC Engine / TurboGrafx-16"},
      {"sgx", "PC Engine SuperGrafx"},
      {"pcecd", "PC Engine CD / TurboGrafx-CD"},
      {"gb", "Game Boy"},
      {"gbc", "Game Boy Color"},
      {"gba", "Game Boy Advance"},
      {"ws", "WonderSwan"},
      {"wsc", "WonderSwan Color"},
      {"ngp", "Neo Geo Pocket"},
      {"ngpc", "Neo Geo Pocket Color"},
      {"ng", "Neo Geo AES"},
      {"a26", "Atari 2600"},
      {"a52", "Atari 5200"},
      {"cv", "ColecoVision"},
      {"msx", "MSX"},
      {"msx2", "MSX2"},
      {"myvision", "Nichibutsu My Vision"},
      {nullptr, nullptr},
    },
    "auto"
  },
  {
    "ares_region",
    "Region Preference",
    "Region Preference",
    "Preferred hardware region when a game supports multiple regions.",
    "Preferred hardware region.",
    "system",
    {
      {"auto", "Auto (NTSC-U > NTSC-J > PAL)"},
      {"NTSC-U", "NTSC-U (North America)"},
      {"NTSC-J", "NTSC-J (Japan)"},
      {"PAL", "PAL (Europe)"},
      {nullptr, nullptr},
    },
    "auto"
  },
  {
    "ares_overscan",
    "Show Overscan",
    "Show Overscan",
    "Display full overscan border pixels instead of cropping to visible safe area.",
    "Show overscan borders.",
    "video",
    {
      {"disabled", "Disabled"},
      {"enabled", "Enabled"},
      {nullptr, nullptr},
    },
    "disabled"
  },
  {
    "ares_color_emulation",
    "Color Emulation",
    "Color Emulation",
    "Enable authentic hardware color palette / LCD color response emulation.",
    "Enable hardware color emulation.",
    "video",
    {
      {"disabled", "Disabled"},
      {"enabled", "Enabled"},
      {nullptr, nullptr},
    },
    "disabled"
  },
  {
    "ares_md_pad",
    "Mega Drive Controller",
    "Mega Drive Controller",
    "Choose 6-button Fighting Pad or 3-button Control Pad on Mega Drive.",
    "Mega Drive controller type.",
    "input",
    {
      {"auto", "Auto (6-Button with compatibility fallback)"},
      {"6button", "6-Button Fighting Pad"},
      {"3button", "3-Button Control Pad"},
      {nullptr, nullptr},
    },
    "auto"
  },
  {nullptr, nullptr, nullptr, nullptr, nullptr, nullptr, {{nullptr, nullptr}}, nullptr},
};

static const struct retro_core_options_v2 kCoreOptionsV2 = {
  const_cast<struct retro_core_option_v2_category*>(kOptionCategories),
  const_cast<struct retro_core_option_v2_definition*>(kOptionDefsV2),
};

static const struct retro_variable kLegacyOptions[] = {
  {"ares_system", "Emulated System; auto|fc|sfc|md|mcd|m32x|ms|gg|sg|pce|sgx|pcecd|gb|gbc|gba|ws|wsc|ngp|ngpc|ng|a26|a52|cv|msx|msx2|myvision"},
  {"ares_region", "Region Preference; auto|NTSC-U|NTSC-J|PAL"},
  {"ares_overscan", "Show Overscan; disabled|enabled"},
  {"ares_color_emulation", "Color Emulation; disabled|enabled"},
  {"ares_md_pad", "Mega Drive Controller; auto|6button|3button"},
  {nullptr, nullptr},
};

void registerCoreOptions() {
  if(!envCb) return;
  unsigned version = 0;
  if(envCb(RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION, &version) && version >= 2) {
    envCb(RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2, const_cast<struct retro_core_options_v2*>(&kCoreOptionsV2));
    return;
  }
  envCb(RETRO_ENVIRONMENT_SET_VARIABLES, const_cast<struct retro_variable*>(kLegacyOptions));
}

// Helper: find an optional/required firmware file in system directory
std::string findFirmwareFile(std::initializer_list<const char*> candidates) {
  std::vector<std::string> searchDirs;
  if(!gSystemDirectory.empty()) {
    searchDirs.push_back(gSystemDirectory);
    searchDirs.push_back(gSystemDirectory + "/ares");
  }
  for(const auto& dir : searchDirs) {
    for(const char* name : candidates) {
      std::string full = dir + "/" + name;
      if(file::exists(full.c_str())) return full;
    }
  }
  return {};
}

// Helper: choose a sandbox-safe temporary directory (works on macOS, iOS, Android, Linux)
std::string resolveTempDirectory() {
  if(!gSaveDirectory.empty() && directory::exists(gSaveDirectory.c_str())) return gSaveDirectory;
  if(!gSystemDirectory.empty() && directory::exists(gSystemDirectory.c_str())) return gSystemDirectory;
#if defined(_WIN32)
  char buf[MAX_PATH] = {};
  DWORD len = GetTempPathA(MAX_PATH, buf);
  if(len > 0 && len < MAX_PATH) {
    std::string out(buf, len);
    std::replace(out.begin(), out.end(), '\\', '/');
    return out;
  }
  return ".";
#else
  if(const char* tmp = std::getenv("TMPDIR"); tmp && tmp[0] != '\0') return std::string(tmp);
  return "/tmp";
#endif
}

// Helper: parse system option string
SystemKind parseSystemKind(const std::string& s) {
  if(s == "fc" || s == "nes") return SystemKind::FC;
  if(s == "sfc" || s == "snes") return SystemKind::SFC;
  if(s == "md" || s == "gen" || s == "genesis") return SystemKind::MD;
  if(s == "mcd" || s == "segacd") return SystemKind::MCD;
  if(s == "m32x" || s == "32x") return SystemKind::M32X;
  if(s == "ms" || s == "sms") return SystemKind::MS;
  if(s == "gg") return SystemKind::GG;
  if(s == "sg" || s == "sg1000") return SystemKind::SG;
  if(s == "pce" || s == "tg16") return SystemKind::PCE;
  if(s == "sgx") return SystemKind::SGX;
  if(s == "pcecd") return SystemKind::PCECD;
  if(s == "gb") return SystemKind::GB;
  if(s == "gbc") return SystemKind::GBC;
  if(s == "gba") return SystemKind::GBA;
  if(s == "ws") return SystemKind::WS;
  if(s == "wsc") return SystemKind::WSC;
  if(s == "ngp") return SystemKind::NGP;
  if(s == "ngpc") return SystemKind::NGPC;
  if(s == "ng" || s == "neogeo") return SystemKind::NG;
  if(s == "a26" || s == "2600") return SystemKind::A26;
  if(s == "a52" || s == "5200") return SystemKind::A52;
  if(s == "cv" || s == "coleco") return SystemKind::CV;
  if(s == "msx") return SystemKind::MSX;
  if(s == "msx2") return SystemKind::MSX2;
  if(s == "myvision") return SystemKind::MyVision;
  return SystemKind::Unknown;
}

bool bytesMatch(const uint8_t* data, size_t size, size_t offset, const char* lit) {
  size_t len = std::strlen(lit);
  if(offset + len > size) return false;
  return std::memcmp(data + offset, lit, len) == 0;
}

bool hasGameBoyLogo(const uint8_t* data, size_t size) {
  static constexpr uint8_t kLogo[16] = {
    0xCE, 0xED, 0x66, 0x66, 0xCC, 0x0D, 0x00, 0x0B,
    0x03, 0x73, 0x00, 0x83, 0x00, 0x0C, 0x00, 0x0D,
  };
  return size >= 0x150 && std::memcmp(data + 0x104, kLogo, sizeof(kLogo)) == 0;
}

bool hasGbaLogo(const uint8_t* data, size_t size) {
  static constexpr uint8_t kGbaLogo[12] = {
    0x24, 0xFF, 0xAE, 0x51, 0x69, 0x9A, 0xA2, 0x21,
    0x3D, 0x84, 0x82, 0x0A,
  };
  return size >= 0xC0 && data[0xB2] == 0x96 && std::memcmp(data + 0x04, kGbaLogo, sizeof(kGbaLogo)) == 0;
}

bool looksLikeSnes(const uint8_t* data, size_t size) {
  size_t offset = ((size & 0x3FF) == 512) ? 512 : 0;
  if(size < offset + 0x8000) return false;
  const uint8_t* rom = data + offset;
  size_t romSize = size - offset;
  auto checkHeader = [&](size_t base) -> bool {
    if(base + 0x40 > romSize) return false;
    uint16_t comp = uint16_t(rom[base + 0x1C]) | (uint16_t(rom[base + 0x1D]) << 8);
    uint16_t csum = uint16_t(rom[base + 0x1E]) | (uint16_t(rom[base + 0x1F]) << 8);
    if((uint16_t)(comp ^ csum) != 0xFFFFu) return false;
    uint16_t resetVec = uint16_t(rom[base + 0x3C]) | (uint16_t(rom[base + 0x3D]) << 8);
    return resetVec >= 0x8000;
  };
  return checkHeader(0x7FC0) || checkHeader(0xFFC0);
}

SystemKind detectFromHeader(const uint8_t* data, size_t size) {
  if(!data || size < 16) return SystemKind::Unknown;

  // iNES / NES 2.0 / UNIF
  if(bytesMatch(data, size, 0, "NES\x1a") || bytesMatch(data, size, 0, "UNIF")) {
    return SystemKind::FC;
  }

  // Mega 32X / Mega Drive (standard header at 0x100)
  if(size >= 0x200) {
    if(bytesMatch(data, size, 0x100, "SEGA 32X")) return SystemKind::M32X;
    if(bytesMatch(data, size, 0x100, "SEGA") || bytesMatch(data, size, 0x100, " SEGA")) {
      return SystemKind::MD;
    }
    for(size_t off = 0x100; off <= 0x10C; ++off) {
      if(bytesMatch(data, size, off, "SEGA")) return SystemKind::MD;
    }
  }

  // Game Boy / Game Boy Color
  if(hasGameBoyLogo(data, size)) {
    return (data[0x143] & 0x80) ? SystemKind::GBC : SystemKind::GB;
  }

  // Game Boy Advance
  if(hasGbaLogo(data, size)) {
    return SystemKind::GBA;
  }

  // Master System / Game Gear ("TMR SEGA" at 0x7FF0, 0x3FF0, or 0x1FF0)
  for(size_t hdr : {size_t(0x7FF0), size_t(0x3FF0), size_t(0x1FF0)}) {
    if(bytesMatch(data, size, hdr, "TMR SEGA")) {
      uint8_t regionCode = (data[hdr + 0x0F] >> 4) & 0x0F;
      if(regionCode == 5 || regionCode == 6 || regionCode == 7) return SystemKind::GG;
      return SystemKind::MS;
    }
  }

  // Neo Geo Pocket / Color
  if(bytesMatch(data, size, 0, "COPYRIGHT BY SNK CORPORATION") ||
     bytesMatch(data, size, 0, " LICENSED BY SNK CORPORATION")) {
    return (size > 0x23 && data[0x23] == 0x10) ? SystemKind::NGPC : SystemKind::NGP;
  }

  // ColecoVision
  if((data[0] == 0x55 && data[1] == 0xAA) || (data[0] == 0xAA && data[1] == 0x55)) {
    return SystemKind::CV;
  }

  // MSX cartridge header
  if(data[0] == 'A' && data[1] == 'B' && size >= 0x4000) {
    uint16_t init = uint16_t(data[2]) | (uint16_t(data[3]) << 8);
    if(init >= 0x4000 && init < 0xC000) return SystemKind::MSX;
  }

  // Super Famicom / SNES LoROM or HiROM header checksum
  if(looksLikeSnes(data, size)) {
    return SystemKind::SFC;
  }

  // Atari 2600 standard power-of-two cartridge sizes
  if(size == 2048 || size == 4096 || size == 8192 || size == 16384 || size == 32768) {
    return SystemKind::A26;
  }

  return SystemKind::Unknown;
}

SystemKind detectSystem(const std::string& path, const uint8_t* data, size_t size) {
  std::string opt = getCoreOption("ares_system", "auto");
  if(opt != "auto") {
    SystemKind forced = parseSystemKind(opt);
    if(forced != SystemKind::Unknown) return forced;
  }

  std::string ext;
  auto dot = path.find_last_of('.');
  if(dot != std::string::npos) {
    ext = path.substr(dot + 1);
    for(char& c : ext) c = (char)std::tolower((unsigned char)c);
  }

  // Unambiguous extensions first
  if(ext == "nes" || ext == "fc" || ext == "unf" || ext == "unif") return SystemKind::FC;
  if(ext == "sfc" || ext == "smc" || ext == "swc" || ext == "fig") return SystemKind::SFC;
  if(ext == "md" || ext == "gen" || ext == "smd") return SystemKind::MD;
  if(ext == "32x") return SystemKind::M32X;
  if(ext == "sms" || ext == "ms") return SystemKind::MS;
  if(ext == "gg") return SystemKind::GG;
  if(ext == "sg") return SystemKind::SG;
  if(ext == "pce") return SystemKind::PCE;
  if(ext == "sgx") return SystemKind::SGX;
  if(ext == "gbc") return SystemKind::GBC;
  if(ext == "gb") {
    const uint8_t* probeData = data;
    size_t probeSize = size;
    std::vector<uint8_t> diskPrefix;
    if((!probeData || probeSize < 0x150) && !path.empty() && file::exists(path.c_str())) {
      auto full = file::read(path.c_str());
      diskPrefix.assign(full.begin(), full.end());
      probeData = diskPrefix.data();
      probeSize = diskPrefix.size();
    }
    if(probeData && probeSize >= 0x150 && (probeData[0x143] & 0x80)) return SystemKind::GBC;
    return SystemKind::GB;
  }
  if(ext == "gba") return SystemKind::GBA;
  if(ext == "ws") return SystemKind::WS;
  if(ext == "wsc") return SystemKind::WSC;
  if(ext == "ngp") return SystemKind::NGP;
  if(ext == "ngc") return SystemKind::NGPC;
  if(ext == "ng") return SystemKind::NG;
  if(ext == "a26") return SystemKind::A26;
  if(ext == "a52") return SystemKind::A52;
  if(ext == "col" || ext == "cv") return SystemKind::CV;
  if(ext == "msx" || ext == "mx1") return SystemKind::MSX;
  if(ext == "msx2" || ext == "mx2") return SystemKind::MSX2;
  if(ext == "myv") return SystemKind::MyVision;

  // CD formats (.cue / .chd): inspect sector 0 header
  if((ext == "cue" || ext == "chd") && !path.empty()) {
    mia::CompactDisc cd;
    auto sector = cd.readDataSector(path.c_str(), 0);
    if(sector.size() >= 16) {
      if(bytesMatch(sector.data(), sector.size(), 0, "SEGADISCSYSTEM") ||
         bytesMatch(sector.data(), sector.size(), 0, "SEGABOOTDISC") ||
         bytesMatch(sector.data(), sector.size(), 0, "SEGADISC")) {
        return SystemKind::MCD;
      }
      return SystemKind::PCECD;
    }
  }

  // Ambiguous extensions (.bin, .rom, or unknown): inspect header magic
  std::vector<uint8_t> diskPrefix;
  const uint8_t* probeData = data;
  size_t probeSize = size;
  if((!probeData || probeSize == 0) && !path.empty() && file::exists(path.c_str())) {
    auto full = file::read(path.c_str());
    diskPrefix.assign(full.begin(), full.end());
    probeData = diskPrefix.data();
    probeSize = diskPrefix.size();
  }
  return detectFromHeader(probeData, probeSize);
}

// ---------------------------------------------------------------------------
// Core Runtime & Platform Implementation (Synchronous Video)
// ---------------------------------------------------------------------------
struct LibretroCore : ares::Platform {
  SystemKind kind = SystemKind::Unknown;
  ares::Node::System root;
  std::shared_ptr<mia::Pak> systemPak;
  std::shared_ptr<mia::Pak> gamePak;
  std::shared_ptr<mia::Pak> biosPak;
  std::vector<ares::Node::Video::Screen> screens;
  std::vector<ares::Node::Audio::Stream> streams;

  std::string tempRomPath;

  // Synchronous video frame buffer (filled directly inside root->run())
  std::vector<uint32_t> videoBuffer;
  uint32_t videoWidth = 256;
  uint32_t videoHeight = 224;
  bool videoFrameReady = false;
  uint32_t lastMdDecimatedWidth = 320;

  // Audio batch buffer (interleaved stereo s16 at 48kHz)
  std::vector<int16_t> audioBuffer;

  // Timing / geometry
  double refreshRate = 60.0;
  uint32_t baseWidth = 256;
  uint32_t baseHeight = 224;
  uint32_t maxWidth = 564;
  uint32_t maxHeight = 480;
  float aspectRatio = 4.0f / 3.0f;

  // Cached fixed state buffer size
  size_t cachedStateSize = 0;

  // Input polling snapshot (cached once per frame on retro_run)
  int16_t padState[4][16] = {};

  auto attach(ares::Node::Object node) -> void override {
    if(auto screen = node->cast<ares::Node::Video::Screen>()) {
      if(root) screens = root->find<ares::Node::Video::Screen>();
    }
    if(auto stream = node->cast<ares::Node::Audio::Stream>()) {
      if(root) streams = root->find<ares::Node::Audio::Stream>();
      stream->setResamplerFrequency(kOutputSampleRate);
    }
  }

  auto detach(ares::Node::Object node) -> void override {
    if(auto screen = node->cast<ares::Node::Video::Screen>()) {
      std::erase(screens, screen);
    }
    if(auto stream = node->cast<ares::Node::Audio::Stream>()) {
      std::erase(streams, stream);
    }
  }

  auto pak(ares::Node::Object node) -> std::shared_ptr<vfs::directory> override {
    const auto name = node->name();
    if(kind == SystemKind::PCECD) {
      if(name == "PC Engine") return systemPak ? systemPak->pak : nullptr;
      if(name == "PC Engine Card") return biosPak ? biosPak->pak : nullptr;
      if(name == "PC Engine CD Disc") return gamePak ? gamePak->pak : nullptr;
    }
    if(kind == SystemKind::MCD) {
      if(name == "Mega Drive") return systemPak ? systemPak->pak : nullptr;
      if(name == "Mega CD Disc") return gamePak ? gamePak->pak : nullptr;
    }
    if(name.endsWith("Cartridge") || name.endsWith("Card") || name.endsWith("Disc")) {
      return gamePak ? gamePak->pak : nullptr;
    }
    return systemPak ? systemPak->pak : nullptr;
  }

  auto refreshRateHint(double rate) -> void override {
    if(rate > 20.0 && rate < 120.0) {
      refreshRate = rate;
    }
  }

  // Fast-path integer horizontal decimation for Mega Drive's 1280px LCM canvas:
  // H40 lines repeat every pixel 4x (320 * 4 = 1280); H32 lines repeat 5x (256 * 5 = 1280).
  // Decimates to crisp native 320px or 256px when uniform across the frame, falling back to
  // full 1280px only on true mid-frame H32/H40 mixed frames.
  bool tryDecimateMegaDrive(const u32* data, uint32_t stridePixels, uint32_t width, uint32_t height) {
    if(width != 1280) return false;

    auto isUniformRepeat = [&](uint32_t factor) -> bool {
      for(uint32_t y = 0; y < height; ++y) {
        const u32* row = data + size_t(y) * stridePixels;
        for(uint32_t x = 0; x < 1280; x += factor) {
          const u32 px = row[x];
          for(uint32_t k = 1; k < factor; ++k) {
            if(row[x + k] != px) return false;
          }
        }
      }
      return true;
    };

    const uint32_t firstFactor = (lastMdDecimatedWidth == 256) ? 5u : 4u;
    const uint32_t secondFactor = (firstFactor == 5u) ? 4u : 5u;

    uint32_t chosenFactor = 0;
    if(isUniformRepeat(firstFactor)) {
      chosenFactor = firstFactor;
    } else if(isUniformRepeat(secondFactor)) {
      chosenFactor = secondFactor;
    } else {
      return false;
    }

    const uint32_t outWidth = 1280u / chosenFactor;
    videoBuffer.resize(size_t(outWidth) * size_t(height));
    for(uint32_t y = 0; y < height; ++y) {
      const u32* src = data + size_t(y) * stridePixels;
      uint32_t* dst = videoBuffer.data() + size_t(y) * outWidth;
      for(uint32_t x = 0; x < outWidth; ++x) {
        dst[x] = src[x * chosenFactor];
      }
    }
    videoWidth = outWidth;
    videoHeight = height;
    lastMdDecimatedWidth = outWidth;
    videoFrameReady = true;
    return true;
  }

  auto video(ares::Node::Video::Screen, const u32* data, u32 pitch, u32 width, u32 height) -> void override {
    if(!data || width == 0 || height == 0) return;
    const uint32_t stridePixels = pitch >> 2;

    if((kind == SystemKind::MD || kind == SystemKind::MCD || kind == SystemKind::M32X) &&
       tryDecimateMegaDrive(data, stridePixels, width, height)) {
      return;
    }

    videoBuffer.resize(size_t(width) * size_t(height));
    for(uint32_t y = 0; y < height; ++y) {
      std::memcpy(videoBuffer.data() + size_t(y) * width,
                  data + size_t(y) * stridePixels,
                  size_t(width) * sizeof(uint32_t));
    }
    videoWidth = width;
    videoHeight = height;
    videoFrameReady = true;
  }

  auto audio(ares::Node::Audio::Stream) -> void override {
    if(streams.empty()) return;

    while(true) {
      for(auto& stream : streams) {
        if(!stream->pending()) return;
      }

      double left = 0.0;
      double right = 0.0;
      for(auto& stream : streams) {
        double buf[2] = {0.0, 0.0};
        u32 channels = stream->read(buf);
        if(channels == 1) {
          left += buf[0];
          right += buf[0];
        } else if(channels >= 2) {
          left += buf[0];
          right += buf[1];
        }
      }

      auto toS16 = [](double v) -> int16_t {
        if(v > 1.0) v = 1.0;
        if(v < -1.0) v = -1.0;
        return static_cast<int16_t>(std::lrint(v * 32767.0));
      };

      audioBuffer.push_back(toS16(left));
      audioBuffer.push_back(toS16(right));
    }
  }

  int portIndexFromName(const string& portName) const {
    if(portName == "Controller Port 2") return 1;
    if(portName == "Controller Port 3") return 2;
    if(portName == "Controller Port 4") return 3;
    return 0;
  }

  int16_t pad(int port, unsigned id) const {
    if(port < 0 || port >= 4 || id >= 16) return 0;
    return padState[port][id];
  }

  auto input(ares::Node::Input::Input node) -> void override {
    auto button = node->cast<ares::Node::Input::Button>();
    if(!button) return;

    auto device = ares::Node::parent(node);
    auto port = device ? ares::Node::parent(device) : ares::Node::Object{};
    int p = port ? portIndexFromName(port->name()) : 0;
    const string name = node->name();

    // Never auto-trigger console hardware reset from joypad
    if(device && device->name() == "Controls" && name == "Reset" && kind != SystemKind::A26 && kind != SystemKind::A52) {
      button->setValue(0);
      return;
    }

    // D-Pad common names
    if(name == "Up" || name == "UP [B]" || name == "X1")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_UP) != 0);
    if(name == "Down" || name == "DOWN [C]" || name == "X3") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_DOWN) != 0);
    if(name == "Left" || name == "LEFT [A]" || name == "X4") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_LEFT) != 0);
    if(name == "Right" || name == "RIGHT [D]" || name == "X2") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_RIGHT) != 0);

    switch(kind) {
    case SystemKind::FC:
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::SFC:
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Y")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_Y) != 0);
      if(name == "X")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_X) != 0);
      if(name == "L")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L) != 0);
      if(name == "R")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::MD:
    case SystemKind::MCD:
    case SystemKind::M32X:
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_Y) != 0);
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "C")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "X")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L) != 0);
      if(name == "Y")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_X) != 0);
      if(name == "Z")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R) != 0);
      if(name == "Mode")   return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::MS:
    case SystemKind::GG:
    case SystemKind::SG:
      if(name == "1")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "2")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Start" || name == "Pause") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::PCE:
    case SystemKind::SGX:
    case SystemKind::PCECD:
      if(name == "II")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "I")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "III")    return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_Y) != 0);
      if(name == "IV")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L) != 0);
      if(name == "V")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_X) != 0);
      if(name == "VI")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Run")    return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::GB:
    case SystemKind::GBC:
    case SystemKind::GBA:
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "L")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L) != 0);
      if(name == "R")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::WS:
    case SystemKind::WSC:
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      if(name == "Y1")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L) != 0);
      if(name == "Y2")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_L2) != 0);
      if(name == "Y3")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R) != 0);
      if(name == "Y4")     return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_R2) != 0);
      break;

    case SystemKind::NGP:
    case SystemKind::NGPC:
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Option") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::NG:
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "C")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_Y) != 0);
      if(name == "D")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_X) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Start")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::A26:
      if(name == "Fire")   return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0 || pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Select") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      if(name == "Reset")  return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      break;

    case SystemKind::A52:
      if(name == "Bottom Fire") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "Top Fire")    return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "Start")       return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      if(name == "Pause")       return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      break;

    case SystemKind::CV:
      if(name == "L")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "R")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      if(name == "1")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_START) != 0);
      if(name == "*")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_SELECT) != 0);
      break;

    case SystemKind::MSX:
    case SystemKind::MSX2:
      if(name == "B")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0);
      if(name == "A")      return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      break;

    case SystemKind::MyVision:
      if(name == "ACTION [E]") return button->setValue(pad(p, RETRO_DEVICE_ID_JOYPAD_B) != 0 || pad(p, RETRO_DEVICE_ID_JOYPAD_A) != 0);
      break;

    default:
      break;
    }

    button->setValue(0);
  }

  void pollAllInputs() {
    if(inputPollCb) inputPollCb();
    if(!inputStateCb) return;
    for(int port = 0; port < 2; ++port) {
      for(unsigned id = 0; id < 16; ++id) {
        padState[port][id] = inputStateCb(port, RETRO_DEVICE_JOYPAD, 0, id);
      }
    }
  }

  void applyRuntimeOptions() {
    if(!root) return;
    bool overscan = getCoreOption("ares_overscan", "disabled") == "enabled";
    bool colorEmu = getCoreOption("ares_color_emulation", "disabled") == "enabled";
    if(auto screen = root->scan<ares::Node::Video::Screen>("Screen")) {
      screen->setOverscan(overscan);
    }
    if(auto node = root->scan<ares::Node::Setting::Boolean>("Color Emulation")) {
      node->setValue(colorEmu);
      node->modify(colorEmu);
    }
  }

  string selectRegion() {
    std::string pref = getCoreOption("ares_region", "auto");
    std::vector<string> order;
    if(pref == "NTSC-U") order = {"NTSC-U", "NTSC", "NTSC-J", "PAL"};
    else if(pref == "NTSC-J") order = {"NTSC-J", "NTSC", "NTSC-U", "PAL"};
    else if(pref == "PAL") order = {"PAL", "NTSC-U", "NTSC-J", "NTSC"};
    else order = {"NTSC-U", "NTSC-J", "NTSC", "PAL"};

    if(gamePak && gamePak->pak) {
      auto regionList = gamePak->pak->attribute("region");
      auto regions = nall::split_and_strip(regionList, ",");
      if(!regions.empty()) {
        for(auto& want : order) {
          if(std::ranges::find(regions, want) != regions.end()) return want;
          if((want == "NTSC-U" || want == "NTSC-J") &&
             std::ranges::find(regions, string{"NTSC"}) != regions.end()) {
            return "NTSC";
          }
        }
        return regions.front();
      }
    }
    return "NTSC-U";
  }

  bool isMdSixButtonIncompatible() const {
    if(!gamePak || !gamePak->pak) return false;
    auto serial = gamePak->pak->attribute("serial");
    static const char* const kPrefixes[] = {
      "GM_T-081056", "GM T-49116", "GM T-74023-", "GM T-50156",
      "GM 00004016", "GM 00001122", "T-88056-50", "GM T-50016",
      "GM T-103026", "GM G-4104 0", "GM MK-1086-", "GM MK-1210",
      "GM T-48036", "GM T-79016", "GM T-113106", "GM T-50216",
      "GM T-95026-",
    };
    for(const char* p : kPrefixes) {
      if(serial.beginsWith(p)) return true;
    }
    return false;
  }

  void unload() {
    if(root) {
      root->save();
      root->unload();
      root.reset();
    }
    screens.clear();
    streams.clear();
    gamePak.reset();
    systemPak.reset();
    biosPak.reset();
    audioBuffer.clear();
    videoBuffer.clear();
    cachedStateSize = 0;
    lastMdDecimatedWidth = 320;
    kind = SystemKind::Unknown;
    if(!tempRomPath.empty()) {
#if defined(_WIN32)
      ::_unlink(tempRomPath.c_str());
#else
      ::unlink(tempRomPath.c_str());
#endif
      tempRomPath.clear();
    }
  }

  bool load(const struct retro_game_info* info) {
    unload();
    if(!info) return false;

    std::string romPath = info->path ? std::string(info->path) : std::string{};
    const uint8_t* romData = static_cast<const uint8_t*>(info->data);
    size_t romSize = info->size;

    kind = detectSystem(romPath, romData, romSize);
    if(kind == SystemKind::Unknown) {
      logMsg(RETRO_LOG_ERROR, "Unable to detect system for '%s'", romPath.c_str());
      return false;
    }

    // If frontend gave in-memory bytes without an on-disk path, materialize a temp file
    if((romPath.empty() || !file::exists(romPath.c_str())) && romData && romSize > 0) {
      std::string tmpDir = resolveTempDirectory();
      if(!tmpDir.empty() && (tmpDir.back() == '/' || tmpDir.back() == '\\')) tmpDir.pop_back();
      std::string ext;
      if(info->path) {
        std::string orig(info->path);
        auto dot = orig.find_last_of('.');
        if(dot != std::string::npos) ext = orig.substr(dot);
      }
#if defined(_WIN32)
      char tmpName[MAX_PATH] = {};
      if(GetTempFileNameA(tmpDir.c_str(), "ars", 0, tmpName) == 0) return false;
      ::_unlink(tmpName);
      tempRomPath = std::string(tmpName) + ext;
      std::replace(tempRomPath.begin(), tempRomPath.end(), '\\', '/');
#else
      std::string tmplStr = tmpDir + "/ares_libretro_XXXXXX";
      std::vector<char> tmpl(tmplStr.begin(), tmplStr.end());
      tmpl.push_back('\0');
      int fd = ::mkstemp(tmpl.data());
      if(fd < 0) return false;
      tempRomPath = std::string(tmpl.data()) + ext;
      ::close(fd);
      ::unlink(tmpl.data());
#endif
      FILE* fp = std::fopen(tempRomPath.c_str(), "wb");
      if(!fp) { tempRomPath.clear(); return false; }
      std::fwrite(romData, 1, romSize, fp);
      std::fclose(fp);
      romPath = tempRomPath;
    }

    if(romPath.empty() || !inode::exists(romPath.c_str())) {
      logMsg(RETRO_LOG_ERROR, "ROM file not accessible: '%s'", romPath.c_str());
      return false;
    }

    auto loadGameAndSystem = [&]() -> bool {
      switch(kind) {
#ifdef CORE_FC
      case SystemKind::FC: {
        gamePak = mia::Medium::create("Famicom");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Famicom");
        if(!systemPak || systemPak->load() != successful) return false;
        string region = selectRegion();
        if(region == "NTSC") region = "NTSC-U";
        if(!ares::Famicom::load(root, {"[Nintendo] Famicom (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        if(gamePak->pak->attribute("system") == "EPSM") {
          if(auto p = root->find<ares::Node::Port>("Expansion Port")) { p->allocate("EPSM"); p->connect(); }
        }
        baseWidth = 256; baseHeight = 224; maxWidth = 283; maxHeight = 240; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_SFC
      case SystemKind::SFC: {
        gamePak = mia::Medium::create("Super Famicom");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Super Famicom");
        if(!systemPak || systemPak->load() != successful) return false;
        // Allow user-supplied external SPC700 IPL ROM override; otherwise clean-room ISC IPL ROM is built in
        if(auto iplPath = findFirmwareFile({"ipl.rom", "spc700.rom", "snes_ipl.rom"}); !iplPath.empty()) {
          auto bytes = file::read(iplPath.c_str());
          if(bytes.size() == 64) {
            systemPak->pak->remove(systemPak->pak->read("ipl.rom"));
            systemPak->pak->append("ipl.rom", bytes);
          }
        }
        ares::SuperFamicom::option("Pixel Accuracy", "true");
        ares::SuperFamicom::option("Deterministic Entropy", "true");
        string region = selectRegion();
        string sfcRegion = (region == "PAL") ? "PAL" : "NTSC";
        if(!ares::SuperFamicom::load(root, {"[Nintendo] Super Famicom (", sfcRegion, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 224; maxWidth = 564; maxHeight = 480; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_MD
      case SystemKind::MD: {
        gamePak = mia::Medium::create("Mega Drive");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Mega Drive");
        if(!systemPak || systemPak->load() != successful) return false;
        ares::MegaDrive::option("TMSS", "false");
        string region = selectRegion();
        if(region == "NTSC") region = "NTSC-U";
        if(!ares::MegaDrive::load(root, {"[Sega] Mega Drive (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        std::string padOpt = getCoreOption("ares_md_pad", "auto");
        string padType = "Fighting Pad";
        if(padOpt == "3button" || (padOpt == "auto" && isMdSixButtonIncompatible())) {
          padType = "Control Pad";
        }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate(padType); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate(padType); p->connect(); }
        baseWidth = 320; baseHeight = 224; maxWidth = 1495; maxHeight = 480; aspectRatio = 4.0f / 3.0f;
        return true;
      }
      case SystemKind::MCD: {
        gamePak = mia::Medium::create("Mega CD");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        string region = selectRegion();
        if(region == "NTSC") region = "NTSC-U";
        std::string biosPath;
        if(region == "PAL") biosPath = findFirmwareFile({"bios_CD_E.bin", "eu_mcd1_9210.bin"});
        else if(region == "NTSC-J") biosPath = findFirmwareFile({"bios_CD_J.bin", "jp_mcd1_9112.bin"});
        else biosPath = findFirmwareFile({"bios_CD_U.bin", "us_scd1_9210.bin"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "Mega CD BIOS not found in system directory");
          return false;
        }
        systemPak = mia::System::create("Mega CD");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        ares::MegaDrive::option("TMSS", "false");
        if(!ares::MegaDrive::load(root, {"[Sega] Mega CD (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Mega CD/Disc Tray")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Control Pad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Control Pad"); p->connect(); }
        baseWidth = 320; baseHeight = 224; maxWidth = 1495; maxHeight = 480; aspectRatio = 4.0f / 3.0f;
        return true;
      }
      case SystemKind::M32X: {
        gamePak = mia::Medium::create("Mega 32X");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Mega 32X");
        if(!systemPak || systemPak->load() != successful) return false;
        ares::MegaDrive::option("TMSS", "false");
#if defined(ARES_DISABLE_JIT) || defined(PLATFORM_IOS)
        ares::MegaDrive::option("Recompiler", "false");
#else
        ares::MegaDrive::option("Recompiler", "true");
#endif
        string region = selectRegion();
        if(region == "NTSC") region = "NTSC-U";
        if(!ares::MegaDrive::load(root, {"[Sega] Mega 32X (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Fighting Pad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Fighting Pad"); p->connect(); }
        baseWidth = 320; baseHeight = 224; maxWidth = 1495; maxHeight = 480; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_MS
      case SystemKind::MS: {
        gamePak = mia::Medium::create("Master System");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Master System");
        std::string biosPath = findFirmwareFile({"bios_U.sms", "bios_E.sms", "bios_J.sms"});
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        string region = selectRegion();
        if(region == "NTSC") region = "NTSC-U";
        if(!ares::MasterSystem::load(root, {"[Sega] Master System (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Expansion Port")) { p->allocate("FM Sound Unit"); p->connect(); }
        baseWidth = 256; baseHeight = 192; maxWidth = 284; maxHeight = 243; aspectRatio = 4.0f / 3.0f;
        return true;
      }
      case SystemKind::GG: {
        gamePak = mia::Medium::create("Game Gear");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Game Gear");
        std::string biosPath = findFirmwareFile({"bios.gg"});
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        string region = selectRegion();
        if(region != "NTSC-J") region = "NTSC-U";
        if(!ares::MasterSystem::load(root, {"[Sega] Game Gear (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        baseWidth = 160; baseHeight = 144; maxWidth = 284; maxHeight = 243; aspectRatio = 10.0f / 9.0f;
        return true;
      }
#endif
#ifdef CORE_SG
      case SystemKind::SG: {
        gamePak = mia::Medium::create("SG-1000");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("SG-1000");
        if(!systemPak || systemPak->load() != successful) return false;
        string region = selectRegion();
        if(region == "PAL") region = "PAL"; else region = "NTSC-J";
        if(!ares::SG1000::load(root, {"[Sega] SG-1000 (", region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 192; maxWidth = 284; maxHeight = 243; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_PCE
      case SystemKind::PCE: {
        gamePak = mia::Medium::create("PC Engine");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("PC Engine");
        if(!systemPak || systemPak->load() != successful) return false;
        ares::PCEngine::option("Pixel Accuracy", "true");
        string region = selectRegion();
        string pceRegion = (region == "NTSC-J") ? "NTSC-J" : "NTSC-U";
        string model = (pceRegion == "NTSC-J") ? "PC Engine" : "TurboGrafx 16";
        if(!ares::PCEngine::load(root, {"[NEC] ", model, " (", pceRegion, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 240; maxWidth = 1120; maxHeight = 242; aspectRatio = 4.0f / 3.0f;
        return true;
      }
      case SystemKind::SGX: {
        gamePak = mia::Medium::create("SuperGrafx");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("SuperGrafx");
        if(!systemPak || systemPak->load() != successful) return false;
        ares::PCEngine::option("Pixel Accuracy", "true");
        if(!ares::PCEngine::load(root, "[NEC] SuperGrafx (NTSC-J)")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 240; maxWidth = 1120; maxHeight = 242; aspectRatio = 4.0f / 3.0f;
        return true;
      }
      case SystemKind::PCECD: {
        gamePak = mia::Medium::create("PC Engine CD");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = findFirmwareFile({"syscard3.pce", "syscard3u.pce", "syscard3j.pce"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "PC Engine CD BIOS (syscard3.pce) not found in system directory");
          return false;
        }
        biosPak = mia::Medium::create("PC Engine");
        if(!biosPak || biosPak->load(biosPath.c_str()) != successful) return false;
        systemPak = mia::System::create("PC Engine");
        if(!systemPak || systemPak->load() != successful) return false;
        ares::PCEngine::option("Pixel Accuracy", "true");
        if(!ares::PCEngine::load(root, "[NEC] PC Engine Duo (NTSC-J)")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("PC Engine CD/Disc Tray")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 240; maxWidth = 1120; maxHeight = 242; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_GB
      case SystemKind::GB:
      case SystemKind::GBC: {
        bool isCgb = (kind == SystemKind::GBC);
        gamePak = mia::Medium::create(isCgb ? "Game Boy Color" : "Game Boy");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create(isCgb ? "Game Boy Color" : "Game Boy");
        if(!systemPak || systemPak->load() != successful) return false;
        std::string bootPath = isCgb
          ? findFirmwareFile({"gbc_bios.bin", "cgb_boot.bin", "boot.cgb-0.rom"})
          : findFirmwareFile({"gb_bios.bin", "dmg_boot.bin", "boot.dmg-1.rom"});
        if(!bootPath.empty()) {
          auto bytes = file::read(bootPath.c_str());
          if(isCgb && bytes.size() == 2304) {
            // Compact standard 2304B CGB boot ROM ([0x000..0x0FF] + [0x200..0x8FF]) to ares's 2048B layout
            std::vector<u8> compacted;
            compacted.reserve(2048);
            compacted.insert(compacted.end(), bytes.begin(), bytes.begin() + 256);
            compacted.insert(compacted.end(), bytes.begin() + 512, bytes.begin() + 2304);
            bytes = std::move(compacted);
          }
          if(!bytes.empty()) {
            systemPak->pak->remove(systemPak->pak->read("boot.rom"));
            systemPak->pak->append("boot.rom", bytes);
          }
        }
        if(!ares::GameBoy::load(root, isCgb ? "[Nintendo] Game Boy Color" : "[Nintendo] Game Boy")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        // Keep Fast Boot disabled: ares's Fast Boot patches Nintendo DMG boot ROM byte offsets,
        // which would corrupt the open-source MIT SameBoy boot ROM.
        if(auto fb = root->find<ares::Node::Setting::Boolean>("Fast Boot")) fb->setValue(false);
        baseWidth = 160; baseHeight = 144; maxWidth = 160; maxHeight = 144; aspectRatio = 10.0f / 9.0f;
        return true;
      }
#endif
#ifdef CORE_GBA
      case SystemKind::GBA: {
        gamePak = mia::Medium::create("Game Boy Advance");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = findFirmwareFile({"gba_bios.bin", "bios.gba"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "GBA BIOS (gba_bios.bin) not found in system directory");
          return false;
        }
        systemPak = mia::System::create("Game Boy Advance");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        ares::GameBoyAdvance::option("Pixel Accuracy", "true");
        if(!ares::GameBoyAdvance::load(root, "[Nintendo] Game Boy Advance")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        baseWidth = 240; baseHeight = 160; maxWidth = 240; maxHeight = 160; aspectRatio = 3.0f / 2.0f;
        return true;
      }
#endif
#ifdef CORE_WS
      case SystemKind::WS:
      case SystemKind::WSC: {
        bool isWsc = (kind == SystemKind::WSC);
        gamePak = mia::Medium::create(isWsc ? "WonderSwan Color" : "WonderSwan");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create(isWsc ? "WonderSwan Color" : "WonderSwan");
        if(!systemPak || systemPak->load() != successful) return false;
        if(!ares::WonderSwan::load(root, isWsc ? "[Bandai] WonderSwan Color" : "[Bandai] WonderSwan")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        baseWidth = 224; baseHeight = 144; maxWidth = 224; maxHeight = 224; aspectRatio = 14.0f / 9.0f;
        return true;
      }
#endif
#ifdef CORE_NGP
      case SystemKind::NGP:
      case SystemKind::NGPC: {
        bool isColor = (kind == SystemKind::NGPC);
        gamePak = mia::Medium::create(isColor ? "Neo Geo Pocket Color" : "Neo Geo Pocket");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = isColor
          ? findFirmwareFile({"ngpc_bios.bin", "bios.ngpc"})
          : findFirmwareFile({"ngp_bios.bin", "bios.ngp"});
        systemPak = mia::System::create(isColor ? "Neo Geo Pocket Color" : "Neo Geo Pocket");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        if(!ares::NeoGeoPocket::load(root, isColor ? "[SNK] Neo Geo Pocket Color" : "[SNK] Neo Geo Pocket")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        baseWidth = 160; baseHeight = 152; maxWidth = 160; maxHeight = 152; aspectRatio = 20.0f / 19.0f;
        return true;
      }
#endif
#ifdef CORE_NG
      case SystemKind::NG: {
        gamePak = mia::Medium::create("Neo Geo");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = findFirmwareFile({"neogeo.zip", "aes-bios.bin", "uni-bios.rom"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "Neo Geo BIOS not found in system directory");
          return false;
        }
        systemPak = mia::System::create("Neo Geo AES");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        if(!ares::NeoGeo::load(root, "[SNK] Neo Geo AES")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Arcade Stick"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Arcade Stick"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Memory Card Slot")) { p->allocate("Memory Card"); p->connect(); }
        baseWidth = 320; baseHeight = 224; maxWidth = 320; maxHeight = 256; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_A26
      case SystemKind::A26: {
        gamePak = mia::Medium::create("Atari 2600");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("Atari 2600");
        if(!systemPak || systemPak->load() != successful) return false;
        string region = selectRegion();
        string a26Region = (region == "PAL") ? "PAL" : "NTSC";
        if(!ares::Atari2600::load(root, {"[Atari] Atari 2600 (", a26Region, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 160; baseHeight = 228; maxWidth = 320; maxHeight = 312; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_A52
      case SystemKind::A52: {
        gamePak = mia::Medium::create("Atari 5200");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = findFirmwareFile({"5200.rom", "atari5200.rom"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "Atari 5200 BIOS (5200.rom) not found in system directory");
          return false;
        }
        systemPak = mia::System::create("Atari 5200");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        if(!ares::Atari5200::load(root, "[Atari] Atari 5200 (NTSC)")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Controller"); p->connect(); }
        baseWidth = 336; baseHeight = 240; maxWidth = 384; maxHeight = 240; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_CV
      case SystemKind::CV: {
        gamePak = mia::Medium::create("ColecoVision");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = findFirmwareFile({"coleco.rom", "colecovision.rom"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "ColecoVision BIOS (coleco.rom) not found in system directory");
          return false;
        }
        systemPak = mia::System::create("ColecoVision");
        if(!systemPak || systemPak->load(biosPath.c_str()) != successful) return false;
        string region = selectRegion();
        string cvRegion = (region == "PAL") ? "PAL" : "NTSC";
        if(!ares::ColecoVision::load(root, {"[Coleco] ColecoVision (", cvRegion, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 192; maxWidth = 284; maxHeight = 243; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_MSX
      case SystemKind::MSX:
      case SystemKind::MSX2: {
        bool is2 = (kind == SystemKind::MSX2);
        gamePak = mia::Medium::create(is2 ? "MSX2" : "MSX");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        std::string biosPath = is2
          ? findFirmwareFile({"MSX2.ROM", "msx2.rom"})
          : findFirmwareFile({"MSX.ROM", "msx.rom"});
        if(biosPath.empty()) {
          logMsg(RETRO_LOG_ERROR, "%s BIOS (%s) not found in system directory",
                 is2 ? "MSX2" : "MSX", is2 ? "MSX2.ROM" : "MSX.ROM");
          return false;
        }
        systemPak = mia::System::create(is2 ? "MSX2" : "MSX");
        if(!systemPak) return false;
        if(is2) {
          std::string subPath = findFirmwareFile({"MSX2EXT.ROM", "msx2ext.rom"});
          if(subPath.empty()) {
            logMsg(RETRO_LOG_ERROR, "MSX2 extension BIOS (MSX2EXT.ROM) not found in system directory");
            return false;
          }
          if(!systemPak->loadMultiple({biosPath.c_str(), subPath.c_str()})) return false;
        } else {
          if(systemPak->load(biosPath.c_str()) != successful) return false;
        }
        string region = selectRegion();
        string mRegion = (region == "PAL") ? "PAL" : "NTSC";
        if(!ares::MSX::load(root, {"[Microsoft] ", is2 ? "MSX2" : "MSX", " (", mRegion, ")"})) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 1")) { p->allocate("Gamepad"); p->connect(); }
        if(auto p = root->find<ares::Node::Port>("Controller Port 2")) { p->allocate("Gamepad"); p->connect(); }
        baseWidth = 256; baseHeight = 212; maxWidth = 568; maxHeight = 480; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
#ifdef CORE_MYVISION
      case SystemKind::MyVision: {
        gamePak = mia::Medium::create("MyVision");
        if(!gamePak || gamePak->load(romPath.c_str()) != successful) return false;
        systemPak = mia::System::create("MyVision");
        if(!systemPak || systemPak->load() != successful) return false;
        if(!ares::MyVision::load(root, "[Nichibutsu] MyVision")) return false;
        if(auto p = root->find<ares::Node::Port>("Cartridge Slot")) { p->allocate(); p->connect(); }
        baseWidth = 256; baseHeight = 192; maxWidth = 284; maxHeight = 243; aspectRatio = 4.0f / 3.0f;
        return true;
      }
#endif
      default:
        return false;
      }
    };

    if(!loadGameAndSystem()) {
      unload();
      return false;
    }

    // Collect attached screens and streams and configure 48kHz resampling
    screens = root->find<ares::Node::Video::Screen>();
    streams = root->find<ares::Node::Audio::Stream>();
    for(auto& stream : streams) {
      stream->setResamplerFrequency(kOutputSampleRate);
    }

    applyRuntimeOptions();
    root->power();

    if(!screens.empty() && screens[0]) {
      if(screens[0]->canvasWidth() > maxWidth) maxWidth = screens[0]->canvasWidth();
      if(screens[0]->canvasHeight() > maxHeight) maxHeight = screens[0]->canvasHeight();
    }

    // Measure exact portable save-state size immediately after power (before frame 1)
    // and then power-reset cleanly so initial state is pristine.
    {
      auto probe = root->serialize(true);
      serializer dspProbe;
      for(auto& stream : streams) {
        static_cast<StreamStateAccessor*>(stream.get())->serializeDsp(dspProbe);
      }
      if(probe.size() > 0) {
        cachedStateSize = sizeof(StateHeader) + size_t(probe.size()) + size_t(dspProbe.size()) + 32768;
      }
      audioBuffer.clear();
      root->power();
      for(auto& stream : streams) {
        stream->setResamplerFrequency(kOutputSampleRate);
      }
    }

    return true;
  }

  void runFrame() {
    if(!root) return;

    bool updated = false;
    if(envCb && envCb(RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE, &updated) && updated) {
      applyRuntimeOptions();
    }

    pollAllInputs();
    audioBuffer.clear();
    videoFrameReady = false;

    // Synchronous execution: Screen::refresh() calls Platform::video() directly on this thread
    root->run();

    if(videoCb) {
      if(videoFrameReady && !videoBuffer.empty()) {
        videoCb(videoBuffer.data(), videoWidth, videoHeight, size_t(videoWidth) * sizeof(uint32_t));
      } else {
        videoCb(nullptr, videoWidth, videoHeight, size_t(videoWidth) * sizeof(uint32_t));
      }
    }

    if(audioBatchCb && !audioBuffer.empty()) {
      audioBatchCb(audioBuffer.data(), audioBuffer.size() / 2);
    }
  }
};

std::unique_ptr<LibretroCore> gCore;

} // namespace

namespace ares_libretro {

auto getSystemDirectory() -> nall::string {
  return nall::string{gSystemDirectory.c_str()};
}

auto getCoreDirectory() -> nall::string {
#if defined(_WIN32)
  HMODULE hMod = nullptr;
  if(GetModuleHandleExA(
       GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
       reinterpret_cast<LPCSTR>(&retro_api_version),
       &hMod)) {
    char buf[MAX_PATH] = {};
    DWORD len = GetModuleFileNameA(hMod, buf, MAX_PATH);
    if(len > 0 && len < MAX_PATH) {
      std::string full(buf, len);
      std::replace(full.begin(), full.end(), '\\', '/');
      auto slash = full.find_last_of('/');
      if(slash != std::string::npos) {
        return nall::string{full.substr(0, slash).c_str()};
      }
    }
  }
  return {};
#else
  Dl_info info{};
  if(dladdr(reinterpret_cast<const void*>(&retro_api_version), &info) && info.dli_fname) {
    std::string full(info.dli_fname);
    auto slash = full.find_last_of('/');
    if(slash != std::string::npos) {
      return nall::string{full.substr(0, slash).c_str()};
    }
  }
  return {};
#endif
}

} // namespace ares_libretro

// ---------------------------------------------------------------------------
// Libretro C ABI Exports
// ---------------------------------------------------------------------------
extern "C" {

RETRO_API unsigned retro_api_version(void) {
  return RETRO_API_VERSION;
}

RETRO_API void retro_set_environment(retro_environment_t cb) {
  envCb = cb;
  if(!cb) return;

  struct retro_log_callback log{};
  if(cb(RETRO_ENVIRONMENT_GET_LOG_INTERFACE, &log)) {
    logCb = log.log;
  }

  const char* dir = nullptr;
  if(cb(RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY, &dir) && dir) {
    gSystemDirectory = dir;
  }
  dir = nullptr;
  if(cb(RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY, &dir) && dir) {
    gSaveDirectory = dir;
  }

  bool noGame = false;
  cb(RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME, &noGame);
  registerCoreOptions();
}

RETRO_API void retro_set_video_refresh(retro_video_refresh_t cb) { videoCb = cb; }
RETRO_API void retro_set_audio_sample(retro_audio_sample_t cb) { audioCb = cb; }
RETRO_API void retro_set_audio_sample_batch(retro_audio_sample_batch_t cb) { audioBatchCb = cb; }
RETRO_API void retro_set_input_poll(retro_input_poll_t cb) { inputPollCb = cb; }
RETRO_API void retro_set_input_state(retro_input_state_t cb) { inputStateCb = cb; }

RETRO_API void retro_set_controller_port_device(unsigned, unsigned) {}

RETRO_API void retro_get_system_info(struct retro_system_info* info) {
  if(!info) return;
  std::memset(info, 0, sizeof(*info));
  info->library_name = "ares";
  info->library_version = "148.0.0-continue.1";
  info->valid_extensions = "nes|fc|unf|unif|sfc|smc|swc|fig|md|gen|bin|smd|32x|sms|ms|gg|sg|pce|sgx|gb|gbc|gba|ws|wsc|ngp|ngc|ng|a26|a52|col|cv|msx|mx1|msx2|mx2|myv|cue|chd";
  info->need_fullpath = false;
  info->block_extract = false;
}

RETRO_API void retro_get_system_av_info(struct retro_system_av_info* info) {
  if(!info) return;
  std::memset(info, 0, sizeof(*info));
  if(gCore) {
    info->geometry.base_width = gCore->baseWidth;
    info->geometry.base_height = gCore->baseHeight;
    info->geometry.max_width = gCore->maxWidth;
    info->geometry.max_height = gCore->maxHeight;
    info->geometry.aspect_ratio = gCore->aspectRatio;
    info->timing.fps = gCore->refreshRate;
  } else {
    info->geometry.base_width = 256;
    info->geometry.base_height = 224;
    info->geometry.max_width = 564;
    info->geometry.max_height = 480;
    info->geometry.aspect_ratio = 4.0f / 3.0f;
    info->timing.fps = 60.0;
  }
  info->timing.sample_rate = kOutputSampleRate;
}

RETRO_API void retro_init(void) {
  gCore = std::make_unique<LibretroCore>();
  ares::platform = gCore.get();
  mia::construct();
}

RETRO_API void retro_deinit(void) {
  if(gCore) {
    gCore->unload();
    ares::platform = nullptr;
    gCore.reset();
  }
}

RETRO_API void retro_reset(void) {
  if(gCore && gCore->root) {
    gCore->root->power(true);
  }
}

RETRO_API void retro_run(void) {
  if(gCore) gCore->runFrame();
}

RETRO_API size_t retro_serialize_size(void) {
  if(!gCore || !gCore->root) return 0;
  return gCore->cachedStateSize;
}

RETRO_API bool retro_serialize(void* data, size_t size) {
  if(!gCore || !gCore->root || !data || size < sizeof(StateHeader)) return false;

  // Portable synchronized state (no raw libco stack dumps) + exact Audio Stream DSP state
  auto s = gCore->root->serialize(true);
  if(s.size() == 0) return false;

  serializer dsp;
  for(auto& stream : gCore->streams) {
    static_cast<StreamStateAccessor*>(stream.get())->serializeDsp(dsp);
  }
  gCore->audioBuffer.clear();

  if(sizeof(StateHeader) + size_t(s.size()) + size_t(dsp.size()) > size) return false;

  std::memset(data, 0, size);
  StateHeader hdr{kStateMagic, kStateVersion, s.size(), dsp.size()};
  auto* out = static_cast<uint8_t*>(data);
  std::memcpy(out, &hdr, sizeof(hdr));
  std::memcpy(out + sizeof(hdr), s.data(), s.size());
  if(dsp.size() > 0) {
    std::memcpy(out + sizeof(hdr) + s.size(), dsp.data(), dsp.size());
  }

  // Re-anchor scheduler._resume to primary thread so continuing execution after
  // serialize(true) is bit-identical to resuming from unserialize().
  {
    serializer resync{s.data(), s.size()};
    gCore->root->unserialize(resync);
    if(dsp.size() > 0) {
      serializer dspResync{dsp.data(), dsp.size()};
      for(auto& stream : gCore->streams) {
        static_cast<StreamStateAccessor*>(stream.get())->serializeDsp(dspResync);
      }
    }
    gCore->audioBuffer.clear();
  }
  return true;
}

RETRO_API bool retro_unserialize(const void* data, size_t size) {
  if(!gCore || !gCore->root || !data || size < sizeof(StateHeader)) return false;

  StateHeader hdr{};
  std::memcpy(&hdr, data, sizeof(hdr));
  if(hdr.magic != kStateMagic || hdr.version != kStateVersion) return false;
  if(hdr.corePayloadSize == 0 ||
     sizeof(StateHeader) + size_t(hdr.corePayloadSize) + size_t(hdr.dspPayloadSize) > size) {
    return false;
  }

  const auto* in = static_cast<const uint8_t*>(data);
  serializer s{in + sizeof(hdr), hdr.corePayloadSize};
  if(!gCore->root->unserialize(s)) return false;

  if(hdr.dspPayloadSize > 0) {
    serializer dsp{in + sizeof(hdr) + hdr.corePayloadSize, hdr.dspPayloadSize};
    for(auto& stream : gCore->streams) {
      static_cast<StreamStateAccessor*>(stream.get())->serializeDsp(dsp);
    }
  }
  gCore->audioBuffer.clear();
  return true;
}

RETRO_API void retro_cheat_reset(void) {}
RETRO_API void retro_cheat_set(unsigned, bool, const char*) {}

RETRO_API bool retro_load_game(const struct retro_game_info* game) {
  if(!gCore) return false;

  if(envCb) {
    enum retro_pixel_format fmt = RETRO_PIXEL_FORMAT_XRGB8888;
    if(!envCb(RETRO_ENVIRONMENT_SET_PIXEL_FORMAT, &fmt)) {
      logMsg(RETRO_LOG_ERROR, "Frontend rejected XRGB8888 pixel format");
      return false;
    }
    const char* dir = nullptr;
    if(envCb(RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY, &dir) && dir) {
      gSystemDirectory = dir;
    }
    dir = nullptr;
    if(envCb(RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY, &dir) && dir) {
      gSaveDirectory = dir;
    }
  }

  return gCore->load(game);
}

RETRO_API bool retro_load_game_special(unsigned, const struct retro_game_info*, size_t) {
  return false;
}

RETRO_API void retro_unload_game(void) {
  if(gCore) gCore->unload();
}

RETRO_API unsigned retro_get_region(void) {
  if(gCore && gCore->refreshRate < 55.0) return RETRO_REGION_PAL;
  return RETRO_REGION_NTSC;
}

RETRO_API void* retro_get_memory_data(unsigned id) {
  if(!gCore || !gCore->gamePak || !gCore->gamePak->pak) return nullptr;
  if(id == RETRO_MEMORY_SAVE_RAM) {
    if(auto fp = gCore->gamePak->pak->write("save.ram")) {
      return fp->data();
    }
  }
  return nullptr;
}

RETRO_API size_t retro_get_memory_size(unsigned id) {
  if(!gCore || !gCore->gamePak || !gCore->gamePak->pak) return 0;
  if(id == RETRO_MEMORY_SAVE_RAM) {
    if(auto fp = gCore->gamePak->pak->read("save.ram")) {
      return fp->size();
    }
  }
  return 0;
}

} // extern "C"
