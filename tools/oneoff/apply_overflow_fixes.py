#!/usr/bin/env python3
"""Apply fixes to overflow violations by adding line breaks.

This script applies the fixes suggested by fix_overflow_violations.py.
"""
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from enwidth import surface, cols, lines, DEFAULT_BUDGET
from textfit import load_jp, load_en

SLOTS_PATH = os.path.join(ROOT, 'text', 'EN', 'slots.tsv')


def find_best_split(words, cells):
    """Find the best split point for words into two lines."""
    best_split = None
    best_widths = None
    
    for i in range(1, len(words)):
        line1 = ' '.join(words[:i])
        line2 = ' '.join(words[i:])
        w1 = cols(line1)
        w2 = cols(line2)
        
        if w1 <= cells and w2 <= cells:
            # Both lines fit, prefer balanced split
            if best_widths is None:
                best_split = (line1, line2)
                best_widths = (w1, w2)
            else:
                # Prefer more balanced split
                diff_old = abs(best_widths[0] - best_widths[1])
                diff_new = abs(w1 - w2)
                if diff_new < diff_old:
                    best_split = (line1, line2)
                    best_widths = (w1, w2)
    
    return best_split


def fix_string(entext, cells):
    """Fix a string that exceeds the budget by adding line breaks."""
    el = lines(entext)
    
    # If already has multiple lines, fix each violating line
    if len(el) > 1:
        new_lines = []
        for line in el:
            width = cols(line)
            if width > cells:
                # This line exceeds the budget, try to break it
                words = line.split()
                if len(words) > 1:
                    split = find_best_split(words, cells)
                    if split:
                        new_lines.append(split[0])
                        new_lines.append(split[1])
                    else:
                        # Can't break it, keep as is
                        new_lines.append(line)
                else:
                    # Single word, can't break it
                    new_lines.append(line)
            else:
                # This line fits, keep as is
                new_lines.append(line)
        
        return '↓'.join(new_lines)
    
    else:
        # Single line, try to break it
        words = entext.split()
        if len(words) > 1:
            split = find_best_split(words, cells)
            if split:
                return f'{split[0]}↓{split[1]}'
        
        # Can't break it, return as is
        return entext


def main():
    # Load the data
    jp = load_jp('text')
    en = load_en(SLOTS_PATH)
    
    fixes = {}
    for addr, (stream, jptext) in jp.items():
        if addr not in en:
            continue
        
        entext = en[addr]
        slot_int = int(addr, 16)
        
        # Determine the budget
        cells, max_lines = surface(slot_int)
        if cells is None:
            cells = DEFAULT_BUDGET
        
        # Check if it exceeds the budget
        el = lines(entext)
        exceeds = False
        for line in el:
            if cols(line) > cells:
                exceeds = True
                break
        
        if exceeds:
            fixed = fix_string(entext, cells)
            if fixed != entext:
                fixes[addr] = (entext, fixed)
    
    print(f'Found {len(fixes)} strings that can be fixed')
    
    if not fixes:
        print('Nothing to fix.')
        return 0
    
    # Show first 10 examples
    print('\nFirst 10 examples:')
    for addr, (old, new) in list(fixes.items())[:10]:
        print(f'{addr}:')
        print(f'  Old: {old}')
        print(f'  New: {new}')
        print()
    
    # Ask for confirmation
    if '--yes' not in sys.argv:
        response = input(f'\nApply {len(fixes)} fixes to {SLOTS_PATH}? [y/N] ')
        if response.lower() != 'y':
            print('Aborted.')
            return 1
    
    # Read the file
    with open(SLOTS_PATH, 'r', encoding='utf-8') as f:
        file_lines = f.readlines()
    
    # Apply fixes
    changed = 0
    new_lines = []
    for line in file_lines:
        if line.startswith('#') or '\t' not in line:
            new_lines.append(line)
            continue
        
        addr, text = line.rstrip('\n').split('\t', 1)
        if addr in fixes:
            old, new = fixes[addr]
            if text == old:
                new_lines.append(f'{addr}\t{new}\n')
                changed += 1
                continue
        
        new_lines.append(line)
    
    # Write the file
    with open(SLOTS_PATH, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f'\nApplied {changed} fixes to {SLOTS_PATH}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
