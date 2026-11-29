# Encoding Formats 🔤🔬

**Explore how text becomes bytes, and see what happens when encodings change.** 🌍🧪

Encoding Formats is an interactive **Python + Tkinter** showroom for experimenting with Unicode, ASCII, Chinese characters, emoji and byte patterns. Type text, choose how to encode and decode it, and compare the results.

## ✨ Features

- 📝 **Live text input** with multilingual, accented text, Chinese, Japanese, Korean and emoji presets.
- 🔄 **Encoding experiments** with separate encoding and decoding controls.
- 🧩 **Error handling modes** to explore replacement characters, ignored characters and encoding failures.
- 🛠️ **Match Decode = Encode** to restore the matching decoding format.
- 🎨 **Visual byte matrix** with byte-value, UTF-8 byte-role and bit-density colours.
- 🔢 **Hexadecimal and binary streams** for inspecting the stored bytes.
- 🔎 **Per-character breakdown** with Unicode code points and character names.
- 📊 **Encoding comparison** showing byte counts and whether each format preserves the text.
- 🐍 **Live Python example** that can be copied from the interface.
- 💾 **Exports** for raw encoded bytes and byte-pattern images.
- 🌗 **Three themes** including Dark Studio, Light Lab and Matrix Terminal.

## 🌍 Supported encodings

| Group | Formats |
| --- | --- |
| Unicode | UTF-8, UTF-8 with BOM, UTF-16, UTF-16 LE, UTF-16 BE, UTF-32 |
| Basic and Western | ASCII, Latin-1, Windows-1252, CP437 |
| East Asian | GBK, Big5, Shift JIS, EUC-KR |

**Unicode** assigns code points to characters. **UTF-8**, for example, defines how those characters are stored as bytes. Chinese characters can be represented using an appropriate Unicode encoding. ASCII supports a smaller character set.

## 🖥️ Requirements

- Python **3.10 or newer**.
- Tkinter and a desktop session.
- The program uses Python's standard library.

Tkinter is included with many Python installations. On Debian or Ubuntu, install `python3-tk` if it is missing. Character display also depends on the fonts installed on your computer.

## ⚙️ Installation

```bash
git clone https://github.com/Python-Swift15/Encoding-Formats.git
cd Encoding-Formats
python3 PY3encodingformats.py
```

On Windows, you can use `py PY3encodingformats.py`.

## 🧭 How to use

1. Choose a preset or enter your own text.
2. Select **Encode Text As**.
3. Select **Decode Bytes As** and compare the resulting text.
4. Inspect the byte matrix, hex and binary streams, character breakdown and encoding comparison tabs.
5. Click **Match Decode = Encode** to use matching formats.
6. Export the raw bytes or byte-pattern image, or copy the Python example.

## 🧪 Try an experiment

Enter `Hello 世界! Café 🚀` and encode it as UTF-8. Decode the bytes as Windows-1252 to observe garbled text. Then match the decoding format to UTF-8 and compare the restored text. Finally, try ASCII to explore what happens to unsupported characters.

## 🏅 Project background

This experiment grew out of my DofE Bronze coding project. We researched whether different character sets, including Chinese characters, could be used to represent images. We built this showroom to understand encoding and byte patterns, then chose ASCII characters for the image converter.

## 🔗 Related projects

| Project | Connection |
| --- | --- |
| [Image-ASCII](https://github.com/Python-Swift15/Image-ASCII) | Converts images to ASCII characters with RGB terminal colours and text styles. |
| [OpenCV-Photos](https://github.com/Python-Swift15/OpenCV-Photos) | Earlier experiments with image pixels, colour channels, greyscale, edges and objects. |

## 📁 Files

| File | Purpose |
| --- | --- |
| `PY3encodingformats.py` | Tkinter encoding showroom |
| `README.md` | Setup, experiments and project background |

## 🛠️ Troubleshooting

**Tkinter is missing**  
Install a Python distribution with Tk support, or your operating system's Tkinter package.

**Text looks garbled**  
Check whether the decoding format matches the encoding format. Mismatched encodings are one of the experiments this app demonstrates.

**Some symbols appear as boxes**  
Choose a font or system with support for those characters.

---

**Made with Python 🐍 and Tkinter 🔤 — experiment, compare, understand.**
