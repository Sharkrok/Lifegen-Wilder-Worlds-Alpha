# Third-party software notices

The corresponding license texts and copyright notices are included in `third-party/`. Source links, versions and recorded archive hashes are listed in `SOURCE_AVAILABILITY.json`. Source archives for the LGPL pygame-ce and libxmp libraries are included in `third-party-source/`.

The Windows game contains the following runtime components:

- CPython 3.12.10 (PSF license and its accompanying Windows distribution notices)
- certifi 2025.04.26
- cffi 1.17.1
- charset-normalizer 3.4.2
- cryptography 42.0.8
- idna 3.10
- PGPy 0.6.0
- platformdirs 3.11.0
- pyasn1 0.6.1
- pygame-ce 2.5.3 (LGPL 2.1 and licenses for included native libraries)
- pygame-gui 0.6.13
- pypresence 4.3.0
- python-i18n 0.3.9
- requests 2.32.3
- StrEnum 0.4.15
- typing-extensions 4.15.0
- ujson 5.10.0
- urllib3 2.4.0
- WavPack 5.6.0 (its original BSD-style license and author list)
- libxmp 4.6.0 (LGPL 2.1)
- OpenSSL 3.0.16 and 3.2.2 (used by CPython and cryptography respectively)
- PyInstaller bootloader and bundled startup support (GPL with the PyInstaller exception; the upstream build pins 6.13.0, but the exact inherited bootloader build has not been independently matched)
- Microsoft Visual C++ and Universal CRT runtime components, subject to [Microsoft's redistribution terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)

The Windows pygame-ce binaries, including the SDL, WavPack and libxmp DLLs, were matched to the published pygame-ce 2.5.3 Windows wheel. Its source package identifies the Windows dependency build inputs and includes the accompanying library license texts. The CPython and OpenSSL DLLs were matched to the official CPython 3.12.10 Windows embeddable distribution.

The matched pygame-ce wheel is [pygame_ce-2.5.3-cp312-cp312-win_amd64.whl](https://files.pythonhosted.org/packages/f3/65/e91c5649f8e9d2a7ebe9c4865480103a522561453a5b8a6d2ae044a01d23/pygame_ce-2.5.3-cp312-cp312-win_amd64.whl). The Windows build inputs documented in its source archive include [SDL 2.30.12](https://github.com/libsdl-org/SDL/tree/release-2.30.12), [SDL_image 2.8.4-pgce](https://github.com/pygame-community/SDL_image/tree/2.8.4-pgce), [SDL_ttf 2.24.0](https://github.com/libsdl-org/SDL_ttf/tree/release-2.24.0), [SDL_mixer 2.8.0](https://github.com/libsdl-org/SDL_mixer/tree/release-2.8.0) and the [prebuilt Windows dependencies](https://github.com/pygame-community/pygame-ce/releases/tag/2.1.3).

The source-only distribution additionally lists installation dependencies in `requirements.txt`. Those dependencies are obtained by the installer or package manager and retain their own licenses.
