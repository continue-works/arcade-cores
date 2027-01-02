本机 Android ARM64 候选，不参与桌面发布。使用 https://github.com/JesseTG/melonds-ds/releases/download/v1.4.0/melondsds_libretro-android-Release.zip ，解包后用 NDK 29.0.14206865 的 llvm-strip --strip-unneeded 移除调试符号。
以 NDK clang 编译 probe.c，包含 libretro.h 并链接 -ldl。在 Android ARM64 模拟器传入移除调试符号后的核心及已授权的 DS 卡带文件，记录加载时的 V2 参数到 options.tsv，去除行尾空白。
运行 mise exec -- python3 package.py 发行包路径 llvm-strip路径 新输出目录，使用 continue-cart inspect、pack、verify，并运行 mise exec -- python3 check.py 制品路径。
