#!/usr/bin/env python3
"""Guard the low-emphasis instruction contrast found in rendered review."""
import re
import unittest
from mop_dashboard import _HEAD

def luminance(value):
    if len(value)==3:value=''.join(c*2 for c in value)
    rgb=[int(value[i:i+2],16)/255 for i in (0,2,4)]
    linear=[c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in rgb]
    return sum(c*w for c,w in zip(linear,(.2126,.7152,.0722)))

def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)

class RepairContrast(unittest.TestCase):
    def test_instruction_text_on_each_actual_surface(self):
        tokens=dict(re.findall(r'--([a-z0-9]+):#([a-f0-9]{3,6})',_HEAD))
        for background in ('paper','surface','lane'):
            with self.subTest(background=background):
                self.assertGreaterEqual(ratio(tokens['ink3'],tokens[background]),4.5)
    def test_small_header_text_on_page(self):
        tokens=dict(re.findall(r'--([a-z0-9]+):#([a-f0-9]{3,6})',_HEAD))
        token=re.search(r'\.kick\{[^}]*color:var\(--([a-z0-9]+)\)',_HEAD).group(1)
        self.assertGreaterEqual(ratio(tokens[token],tokens['paper']),4.5)
    def test_observed_original_pair_is_below_threshold(self):
        self.assertLess(ratio('6d6b69','e9eaec'),4.5)

if __name__=='__main__':unittest.main()
