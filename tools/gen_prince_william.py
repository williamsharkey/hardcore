#!/usr/bin/env python3
"""Generate the 13×27 Prince William bitmap from the original Hairline strike."""
import argparse
import gzip

from gen_hairline_compact import ROOT, build_font as hairline
from gen_hairline_widths import encode_bdf

OUTPUT = ROOT / 'font/hairline/prince-william-13x27.bdf.gz'

# The reviewed contours and hand edits are combined here relative to Hairline
# 13×27 (u). Row zero is at the top. Each BDF word has 13 left-aligned pixels.
ROWS = {
    'a': {8: 0x1F80, 9: 0x2040, 10: 0x4020, 15: 0x4020, 21: 0x1FD8},
    'b': {10: 0x4020},
    'c': {10: 0x4000, 11: 0x4000},
    'd': {8: 0x0FE0, 9: 0x1020, 19: 0x2020, 20: 0x1060, 21: 0x0F90},
    'e': {10: 0x4020, 14: 0x7FC0, 15: 0x4000, 20: 0x30E0, 21: 0x0F00},
    'g': {
        8: 0x0F80, 9: 0x1040, 19: 0x2060, 20: 0x10A0, 21: 0x0F20, 24: 0x2040,
        25: 0x1F80,
    },
    'h': {8: 0x5F00, 9: 0x6080},
    'i': {3: 0x0800, 4: 0x1C00, 5: 0x0800, 8: 0x1800, 21: 0x0380},
    'j': {3: 0x0080, 4: 0x01C0, 5: 0x0080, 8: 0x0180},
    'k': {
        10: 0x2080, 11: 0x2100, 12: 0x2200, 13: 0x2400, 14: 0x3800, 15: 0x2400,
        16: 0x2200, 18: 0x2080,
    },
    'm': {
        8: 0xB9C0, 9: 0x4620, 10: 0x4210, 11: 0x4210, 12: 0x4210, 13: 0x4210,
        14: 0x4210, 15: 0x4210, 16: 0x4210, 17: 0x4210, 18: 0x4210, 19: 0x4210,
        20: 0x4208, 21: 0x4208,
    },
    'n': {8: 0x5F00, 9: 0x6080, 11: 0x4040},
    'o': {10: 0x4020},
    'p': {8: 0x7F00, 9: 0x4080, 19: 0x4040, 20: 0x4080, 21: 0x7F00},
    'q': {10: 0x4020},
    'r': {8: 0x0780, 9: 0x4860, 10: 0x5000, 11: 0x2000, 12: 0x4000},
    's': {
        8: 0x0F00, 9: 0x30C0, 10: 0x4020, 13: 0x3000, 14: 0x0C00, 15: 0x0300,
        16: 0x00C0, 19: 0x4020, 20: 0x30C0, 21: 0x0F00,
    },
    't': {20: 0x0220, 21: 0x01C0},
    'u': {21: 0x1FD0},
    'v': {
        8: 0x4010, 9: 0x2020, 10: 0x2020, 11: 0x1040, 12: 0x1040, 13: 0x0880,
        14: 0x0880, 15: 0x0880, 16: 0x0500, 17: 0x0500, 18: 0x0500, 19: 0x0200,
        20: 0x0200, 21: 0x0200,
    },
    'w': {
        8: 0x4010, 9: 0x4010, 10: 0x4010, 11: 0x4210, 12: 0x4210, 13: 0x4210,
        14: 0x4210, 15: 0x4210, 16: 0x4210, 17: 0x4210, 18: 0x4210, 19: 0x4210,
        20: 0x2520, 21: 0x18C0,
    },
    'x': {
        8: 0x4010, 9: 0x2020, 10: 0x1040, 11: 0x0880, 12: 0x0880, 13: 0x0500,
        14: 0x0200, 15: 0x0200, 16: 0x0500, 17: 0x0880, 18: 0x0880, 19: 0x1040,
        20: 0x2020, 21: 0x4010,
    },
    'y': {20: 0x2020, 21: 0x1FE0},
    'z': {11: 0x0080, 12: 0x0100, 14: 0x0200},

    'B': {13: 0x4020},
    'C': {17: 0x4020},
    'K': {
        8: 0x4200, 11: 0x5000, 12: 0x6000, 13: 0x5000, 14: 0x4800, 15: 0x4400,
        16: 0x4200, 17: 0x4200,
    },
    'M': {8: 0x4890, 9: 0x4510, 10: 0x4510, 11: 0x4210},
    'N': {12: 0x4420, 13: 0x4220, 15: 0x40A0, 16: 0x4060, 17: 0x4020},
    'P': {11: 0x4020},
    'Q': {19: 0x4220},
    'R': {11: 0x4020, 16: 0x4400, 17: 0x4200},
    'S': {11: 0x3000, 12: 0x0C00, 13: 0x0300, 14: 0x00C0},
    'V': {
        4: 0x4010, 5: 0x4010, 6: 0x2020, 7: 0x2020, 8: 0x2020, 9: 0x2020,
        10: 0x1040, 11: 0x1040, 12: 0x1040, 13: 0x0880, 14: 0x0880, 15: 0x0880,
        16: 0x0500, 17: 0x0500, 18: 0x0500, 19: 0x0500, 20: 0x0200, 21: 0x0200,
    },
    'W': {14: 0x4210, 15: 0x4510, 16: 0x4510, 17: 0x4890},
    'X': {
        4: 0x4010, 5: 0x2020, 6: 0x2020, 7: 0x1040, 8: 0x1040, 9: 0x0880,
        10: 0x0500, 11: 0x0500, 12: 0x0200, 13: 0x0200, 14: 0x0500, 15: 0x0500,
        16: 0x0880, 17: 0x1040, 18: 0x1040, 19: 0x2020, 20: 0x2020, 21: 0x4010,
    },
    'Y': {
        4: 0x4010, 5: 0x4010, 6: 0x2020, 7: 0x2020, 8: 0x1040, 9: 0x1040,
        10: 0x0880, 11: 0x0880, 12: 0x0500, 13: 0x0500, 14: 0x0200, 15: 0x0200,
        16: 0x0200, 17: 0x0200, 18: 0x0200, 19: 0x0200, 20: 0x0200, 21: 0x0200,
    },
    'Z': {
        6: 0x0040, 7: 0x0040, 8: 0x0080, 9: 0x0080, 10: 0x0100, 11: 0x0200,
        12: 0x0200, 14: 0x0400, 15: 0x0800, 16: 0x1000, 17: 0x1000, 18: 0x2000,
        19: 0x2000,
    },

    '0': {12: 0x4220, 15: 0x5020, 16: 0x6020, 17: 0x4020},
    '2': {12: 0x0080, 13: 0x0100, 14: 0x0200, 15: 0x0200, 16: 0x0400},
    '3': {11: 0x0020},
    '4': {8: 0x0220, 13: 0x4020},
    '5': {13: 0x0020},
    '6': {13: 0x4020},
    '7': {8: 0x0020, 13: 0x0100, 15: 0x0200, 16: 0x0200},
    '8': {11: 0x4020},
    '9': {12: 0x4020},

    '$': {7: 0x4420, 8: 0x4400, 11: 0x3400, 12: 0x0C00, 13: 0x0700, 14: 0x04C0},
    '%': {
        5: 0x3020, 6: 0x4820, 8: 0x4840, 10: 0x0080, 12: 0x0100, 13: 0x0200,
        15: 0x0400, 17: 0x08C0, 18: 0x1120,
    },
    '&': {
        9: 0x2100, 10: 0x2200, 11: 0x1400, 12: 0x0800, 13: 0x1400, 14: 0x2200,
        15: 0x4120, 16: 0x4140, 17: 0x4080, 18: 0x4140, 19: 0x4140, 20: 0x2220,
        21: 0x1C20,
    },
    '(': {19: 0x0400, 20: 0x0300},
    ')': {8: 0x0080, 17: 0x0080, 19: 0x0100, 20: 0x0600},
    '?': {13: 0x0200},
    '@': {6: 0x4010, 17: 0x4410, 18: 0x43F0},
    '{': {12: 0x0800, 13: 0x0800, 19: 0x0400, 20: 0x0300},
    '}': {12: 0x0080, 13: 0x0080, 19: 0x0100, 20: 0x0600},
    '~': {11: 0x4220},
}


def generate_bdf():
    # Apply edits to finished bitmaps so that accented forms, box drawing
    # and all other glyphs keep their original pixels.
    glyphs = hairline(13, 27)
    for char, changes in ROWS.items():
        bitmap = glyphs[ord(char)][1]
        for y, bits in changes.items():
            if not (0 <= y < 27 and 0 <= bits < 65536 and bits & 7 == 0):
                raise ValueError(f'Invalid 13x27 BDF row for {char!r} at {y}')
            bitmap[y] = bits >> 3
    return encode_bdf(glyphs, 13, 27, 'tools/gen_prince_william.py',
                      family='Prince William', description='hand-edited Hairline 13x27')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    raw = generate_bdf()
    if args.check:
        if not OUTPUT.exists() or gzip.decompress(OUTPUT.read_bytes()) != raw:
            raise SystemExit(f'{OUTPUT.name} differs from the generated font')
    else:
        data = bytearray(gzip.compress(raw, compresslevel=9, mtime=0))
        data[9] = 255  # Keep the gzip OS byte independent of the build host.
        OUTPUT.write_bytes(data)
    print(OUTPUT.name, 'verified' if args.check else 'generated')


if __name__ == '__main__':
    main()
