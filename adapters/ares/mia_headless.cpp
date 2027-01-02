/*
 * Headless mia library compilation unit for unified Libretro ares core.
 * Copyright (c) 2026 Continue Arcade contributors.
 * SPDX-License-Identifier: ISC
 *
 * Compiles only clean permissive 8/16-bit & portable media/system loaders
 * without hiro/ruby GUI dependencies and without embedded proprietary firmware.
 */

#if !defined(_WIN32)
#include <dlfcn.h>
#endif

#define MIA_LIBRARY
#include <mia/mia.hpp>
#include <mia_embedded_sfc_boards.hpp>
#include <TZXFile.h>

namespace ares_libretro {
  auto getSystemDirectory() -> nall::string;
  auto getCoreDirectory() -> nall::string;
}

namespace mia {

std::function<string ()> homeLocation = [] {
  auto dir = ares_libretro::getSystemDirectory();
  if(dir) return string{dir, "/ares/"};
  return string{Path::userData(), "ares/"};
};
std::function<string ()> saveLocation = [] { return string{}; };
std::vector<string> media;

auto locate(const string& name) -> string {
  // 1. Frontend Libretro system directory (system_dir/ares/<name> then system_dir/<name>)
  if(auto sysDir = ares_libretro::getSystemDirectory()) {
    string candidate = {sysDir, "/ares/", name};
    if(inode::exists(candidate)) return candidate;
    candidate = {sysDir, "/", name};
    if(inode::exists(candidate)) return candidate;
  }

  // 2. Directory containing the core shared library (and parent Cart root cores/ares/Database/)
  if(auto coreDir = ares_libretro::getCoreDirectory()) {
    string candidate = {coreDir, "/", name};
    if(inode::exists(candidate)) return candidate;
    candidate = {coreDir, "/../../", name};
    if(inode::exists(candidate)) return candidate;
  }

  // 3. Application / user data directories (upstream fallback)
  string location = {Path::program(), name};
  if(inode::exists(location)) return location;

  location = {Path::userData(), "ares/", name};
  if(inode::exists(location)) return location;

  location = {Path::sharedData(), "ares/", name};
  if(inode::exists(location)) return location;

  return {};
}

auto operator+=(string& lhs, const string& rhs) -> string& {
  lhs.append(rhs);
  return lhs;
}

auto hexString(std::span<const u8> view) -> string {
  string s;
  for(u8 n : view) s.append(hex(n, 2L), " ");
  return s.stripRight();
}

#include <mia/settings/settings.cpp>
#include <mia/pak/pak.cpp>

namespace Systems {
  #include <mia/system/atari-2600.cpp>
  #include <mia/system/atari-5200.cpp>
  #include <mia/system/colecovision.cpp>
  #include <mia/system/myvision.cpp>
  #include <mia/system/famicom.cpp>
  #include <mia/system/game-boy.cpp>
  #include <mia/system/game-boy-color.cpp>
  #include <mia/system/game-boy-advance.cpp>
  #include <mia/system/master-system.cpp>
  #include <mia/system/game-gear.cpp>
  #include <mia/system/mega-drive.cpp>
  #include <mia/system/mega-32x.cpp>
  #include <mia/system/mega-cd.cpp>
  #include <mia/system/msx.cpp>
  #include <mia/system/msx2.cpp>
  #include <mia/system/neo-geo-aes.cpp>
  #include <mia/system/neo-geo-pocket.cpp>
  #include <mia/system/neo-geo-pocket-color.cpp>
  #include <mia/system/pc-engine.cpp>
  #include <mia/system/supergrafx.cpp>
  #include <mia/system/sg-1000.cpp>
  struct SuperFamicom : System {
    auto name() -> string override { return "Super Famicom"; }
    auto load(string) -> LoadResult override {
      this->location = locate();
      pak = std::make_shared<vfs::directory>();
      pak->append("ipl.rom", Resource::SuperFamicom::IPLROM);
      if(auto romLocation = mia::locate("Database/Super Famicom Boards.bml"); romLocation && inode::exists(romLocation)) {
        pak->append("boards.bml", file::read(romLocation));
      } else {
        std::vector<u8> embedded(
          mia_embedded::kSuperFamicomBoardsBml,
          mia_embedded::kSuperFamicomBoardsBml + mia_embedded::kSuperFamicomBoardsBmlSize
        );
        pak->append("boards.bml", embedded);
      }
      return successful;
    }
    auto save(string) -> bool override { return true; }
  };
  #include <mia/system/wonderswan.cpp>
  #include <mia/system/wonderswan-color.cpp>
}

auto System::create(string name) -> std::shared_ptr<Pak> {
  if(name == "Atari 2600") return std::make_shared<Systems::Atari2600>();
  if(name == "Atari 5200") return std::make_shared<Systems::Atari5200>();
  if(name == "ColecoVision") return std::make_shared<Systems::ColecoVision>();
  if(name == "MyVision") return std::make_shared<Systems::MyVision>();
  if(name == "Famicom") return std::make_shared<Systems::Famicom>();
  if(name == "Game Boy") return std::make_shared<Systems::GameBoy>();
  if(name == "Game Boy Color") return std::make_shared<Systems::GameBoyColor>();
  if(name == "Game Boy Advance") return std::make_shared<Systems::GameBoyAdvance>();
  if(name == "Master System") return std::make_shared<Systems::MasterSystem>();
  if(name == "Game Gear") return std::make_shared<Systems::GameGear>();
  if(name == "Mega Drive") return std::make_shared<Systems::MegaDrive>();
  if(name == "Mega 32X") return std::make_shared<Systems::Mega32X>();
  if(name == "Mega CD") return std::make_shared<Systems::MegaCD>();
  if(name == "MSX") return std::make_shared<Systems::MSX>();
  if(name == "MSX2") return std::make_shared<Systems::MSX2>();
  if(name == "Neo Geo AES") return std::make_shared<Systems::NeoGeoAES>();
  if(name == "Neo Geo Pocket") return std::make_shared<Systems::NeoGeoPocket>();
  if(name == "Neo Geo Pocket Color") return std::make_shared<Systems::NeoGeoPocketColor>();
  if(name == "PC Engine") return std::make_shared<Systems::PCEngine>();
  if(name == "SuperGrafx") return std::make_shared<Systems::SuperGrafx>();
  if(name == "SG-1000") return std::make_shared<Systems::SG1000>();
  if(name == "Super Famicom") return std::make_shared<Systems::SuperFamicom>();
  if(name == "WonderSwan") return std::make_shared<Systems::WonderSwan>();
  if(name == "WonderSwan Color") return std::make_shared<Systems::WonderSwanColor>();
  return {};
}

auto System::locate() -> string {
  return {mia::homeLocation(), name(), ".sys/"};
}

namespace Media {
  std::vector<Database> databases;
  #include <mia/medium/mame.cpp>
  #include <mia/medium/arcade.cpp>
  #include <mia/medium/atari-2600.cpp>
  #include <mia/medium/atari-5200.cpp>
  #include <mia/medium/colecovision.cpp>
  #include <mia/medium/myvision.cpp>
  #include <mia/medium/famicom.cpp>
  #include <mia/medium/game-boy.cpp>
  #include <mia/medium/game-boy-color.cpp>
  #include <mia/medium/game-boy-advance.cpp>
  #include <mia/medium/master-system.cpp>
  #include <mia/medium/game-gear.cpp>
  #include <mia/medium/mega-drive.cpp>
  #include <mia/medium/mega-32x.cpp>
  #include <mia/medium/mega-cd.cpp>
  #include <mia/medium/msx.cpp>
  #include <mia/medium/msx2.cpp>
  #include <mia/medium/neo-geo.cpp>
  #include <mia/medium/neo-geo-pocket.cpp>
  #include <mia/medium/neo-geo-pocket-color.cpp>
  #include <mia/medium/pc-engine.cpp>
  #include <mia/medium/pc-engine-cd.cpp>
  #include <mia/medium/supergrafx.cpp>
  #include <mia/medium/sg-1000.cpp>
  #include <mia/medium/super-famicom.cpp>
  #include <mia/medium/wonderswan.cpp>
  #include <mia/medium/wonderswan-color.cpp>
}

auto Medium::create(string name) -> std::shared_ptr<Pak> {
  if(name == "Atari 2600") return std::make_shared<Media::Atari2600>();
  if(name == "Atari 5200") return std::make_shared<Media::Atari5200>();
  if(name == "ColecoVision") return std::make_shared<Media::ColecoVision>();
  if(name == "MyVision") return std::make_shared<Media::MyVision>();
  if(name == "Famicom") return std::make_shared<Media::Famicom>();
  if(name == "Game Boy") return std::make_shared<Media::GameBoy>();
  if(name == "Game Boy Color") return std::make_shared<Media::GameBoyColor>();
  if(name == "Game Boy Advance") return std::make_shared<Media::GameBoyAdvance>();
  if(name == "Master System") return std::make_shared<Media::MasterSystem>();
  if(name == "Game Gear") return std::make_shared<Media::GameGear>();
  if(name == "Mega Drive") return std::make_shared<Media::MegaDrive>();
  if(name == "Mega 32X") return std::make_shared<Media::Mega32X>();
  if(name == "Mega CD") return std::make_shared<Media::MegaCD>();
  if(name == "MSX") return std::make_shared<Media::MSX>();
  if(name == "MSX2") return std::make_shared<Media::MSX2>();
  if(name == "Neo Geo") return std::make_shared<Media::NeoGeo>();
  if(name == "Neo Geo Pocket") return std::make_shared<Media::NeoGeoPocket>();
  if(name == "Neo Geo Pocket Color") return std::make_shared<Media::NeoGeoPocketColor>();
  if(name == "PC Engine") return std::make_shared<Media::PCEngine>();
  if(name == "PC Engine CD") return std::make_shared<Media::PCEngineCD>();
  if(name == "SuperGrafx") return std::make_shared<Media::SuperGrafx>();
  if(name == "SG-1000") return std::make_shared<Media::SG1000>();
  if(name == "Super Famicom") return std::make_shared<Media::SuperFamicom>();
  if(name == "WonderSwan") return std::make_shared<Media::WonderSwan>();
  if(name == "WonderSwan Color") return std::make_shared<Media::WonderSwanColor>();
  if(name == "Tape") return std::make_shared<Tape>();
  return {};
}

auto Medium::loadDatabase() -> bool {
  for(auto& database : Media::databases) {
    if(database.name == name()) return true;
  }

  Database database;
  database.name = name();
  auto databaseFile = locate({"Database/", name(), ".bml"});
  if(databaseFile && inode::exists(databaseFile)) {
    database.list = BML::unserialize(file::read(databaseFile));
  }
  Media::databases.push_back(std::move(database));
  return true;
}

auto Medium::database() -> Database {
  loadDatabase();
  for(auto& database : Media::databases) {
    if(database.name == name()) return database;
  }
  return {};
}

auto Medium::manifestDatabase(string sha256) -> string {
  loadDatabase();
  for(auto& database : Media::databases) {
    if(database.name == name()) {
      for(auto node : database.list) {
        if(node["sha256"].string() == sha256) {
          return BML::serialize(node);
        }
      }
    }
  }
  return {};
}

auto Medium::manifestDatabaseArcade(string rom) -> string {
  auto source = database();
  for(auto node : source.list) {
    if(node["name"].string().iequals(rom)) return BML::serialize(node);
  }
  return {};
}

auto Medium::arcadeRomAvailable(string, Markup::Node) -> bool {
  return false;
}

auto CompactDisc::manifestAudio(string location) -> string {
  string manifest;
  manifest += "game\n";
  manifest += {"  name:  ", Medium::name(location), "\n"};
  manifest += {"  title: ", Medium::name(location), "\n"};
  manifest += "  region: NTSC, NTSC-J, NTSC-U, PAL\n";
  manifest += "  audio\n";
  return manifest;
}

auto CompactDisc::isAudioCd(string pathname) -> bool {
  auto fp = file::open({pathname, "cd.rom"}, file::mode::read);
  if(!fp) return {};

  std::vector<u8> toc;
  toc.resize(96 * 7500);
  for(u32 sector : range(7500)) fp.read({toc.data() + 96 * sector, 96});
  CD::Session session;
  session.decode(toc, 96);

  for(u32 trackID : range(100)) {
    if(auto& track = session.tracks[trackID]) {
      if(track.isData()) return false;
    }
  }
  return true;
}

auto CompactDisc::readDataSector(string pathname, u32 sectorID) -> std::vector<u8> {
  if(pathname.iendsWith(".bcd")) return readDataSectorBCD(pathname, sectorID);
  if(pathname.iendsWith(".cue")) return readDataSectorCUE(pathname, sectorID);
#if defined(ARES_ENABLE_CHD)
  if(pathname.iendsWith(".chd")) return readDataSectorCHD(pathname, sectorID);
#endif
  return {};
}

auto CompactDisc::readDataSectorBCD(string pathname, u32 sectorID) -> std::vector<u8> {
  auto fp = file::open({pathname, "cd.rom"}, file::mode::read);
  if(!fp) return {};

  std::vector<u8> toc;
  toc.resize(96 * 7500);
  for(u32 sector : range(7500)) fp.read({toc.data() + 96 * sector, 96});
  CD::Session session;
  session.decode(toc, 96);

  for(u32 trackID : range(100)) {
    if(auto& track = session.tracks[trackID]) {
      if(!track.isData()) continue;
      if(auto index = track.index(1)) {
        std::vector<u8> sector;
        sector.resize(2448);
        fp.seek(2448 * (abs(session.leadIn.lba) + index->lba + sectorID) + 16);
        fp.read({sector.data(), 2448});
        return sector;
      }
    }
  }
  return {};
}

auto CompactDisc::readDataSectorCUE(string filename, u32 sectorID) -> std::vector<u8> {
  Decode::CUE cuesheet;
  if(!cuesheet.load(filename, nullptr, nullptr)) return {};

  for(auto& file : cuesheet.files) {
    u64 offset = file.skipBytes();
    auto location = string{Location::path(filename), file.name};

    if(file.type == "binary") {
      auto binary = file::open(location, nall::file::mode::read);
      if(!binary) continue;
      for(auto& track : file.tracks) {
        for(auto& index : track.indices) {
          u32 sectorSize = 0;
          if(track.type == "mode1/2048") sectorSize = 2048;
          if(track.type == "mode1/2352") sectorSize = 2352;
          if(track.type == "mode2/2352") sectorSize = 2352;
          if(sectorSize && index.number == 1) {
            binary.seek(offset + (sectorSize * sectorID) + (sectorSize == 2352 ? 16 : 0));
            std::vector<u8> sector;
            sector.resize(2048);
            binary.read({sector.data(), sector.size()});
            return sector;
          }
          offset += track.sectorSize() * index.sectorCount();
        }
      }
    }

    if(file.type == "wave") {
      Decode::WAV wave;
      if(!wave.open(location)) continue;
      offset += wave.headerSize;
      for(auto& track : file.tracks) {
        for(auto& index : track.indices) {
          offset += track.sectorSize() * index.sectorCount();
        }
      }
    }
  }
  return {};
}

#if defined(ARES_ENABLE_CHD)
auto CompactDisc::readDataSectorCHD(string filename, u32 sectorID) -> std::vector<u8> {
  Decode::CHD chd;
  if(!chd.load(filename)) return {};

  for(auto& track : chd.tracks) {
    if(track.type == "AUDIO") continue;
    for(auto& index : track.indices) {
      if(index.number != 1) continue;
      auto sector = chd.read(index.lba + sectorID);
      std::vector<u8> output;
      output.resize(2048);
      if(sector.size() == 2048) {
        memory::copy(output.data(), output.size(), sector.data(), output.size());
        return output;
      }
      memory::copy(output.data(), output.size(), sector.data() + 16, output.size());
      return output;
    }
  }
  return {};
}
#endif

auto LaserDisc::readDataSector(string, string, u32) -> std::vector<u8> {
  return {};
}

auto Tape::load(string location) -> LoadResult {
  if(!inode::exists(location)) return romNotFound;
  return unsupportedMedia;
}

auto Tape::save(string) -> bool {
  return true;
}

auto Tape::analyze(string) -> string {
  return {};
}

auto setHomeLocation(std::function<string ()> callback) -> void {
  homeLocation = callback;
}

auto setSaveLocation(std::function<string ()> callback) -> void {
  saveLocation = callback;
}

auto construct() -> void {
  static bool initialized = false;
  if(initialized) return;
  initialized = true;
}

auto identify(const string&) -> std::vector<string> {
  return {};
}

auto import(std::shared_ptr<Pak>, const string&) -> bool {
  return false;
}

}
