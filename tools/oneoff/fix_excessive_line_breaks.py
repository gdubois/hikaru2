#!/usr/bin/env python3
"""Fix strings with unnecessary line breaks by reducing to fewer lines where possible.

This script finds strings that have multiple line breaks but could fit in fewer lines
within the surface budget, and suggests better splits.
"""
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from enwidth import surface, lowfield, cols, lines

SLOTS_PATH = os.path.join(ROOT, 'text', 'EN', 'slots.tsv')


def find_best_split_2lines(words, cells):
    """Find the best split point to fit words into 2 lines."""
    best_split = None
    best_balance = float('inf')
    
    for i in range(1, len(words)):
        line1 = ' '.join(words[:i])
        line2 = ' '.join(words[i:])
        w1 = cols(line1)
        w2 = cols(line2)
        
        if w1 <= cells and w2 <= cells:
            # Both lines fit, prefer balanced split
            balance = abs(w1 - w2)
            if balance < best_balance:
                best_split = (line1, line2)
                best_balance = balance
    
    return best_split


def fix_string(entext, cells):
    """Fix a string by reducing the number of lines if possible."""
    el = lines(entext)
    
    # If only 1 line, nothing to fix
    if len(el) <= 1:
        return None
    
    # Try to fit in 2 lines
    words = entext.replace('↓', ' ').split()
    if len(words) <= 1:
        return None
    
    split = find_best_split_2lines(words, cells)
    if split:
        return f'{split[0]}↓{split[1]}'
    
    return None


def main():
    fixes = {}
    
    # Read the file
    with open(SLOTS_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or '\t' not in line:
                continue
            
            addr, text = line.rstrip('\n').split('\t', 1)
            slot_int = int(addr, 16)
            
            # Determine the budget: check surface first, then lowfield, then default
            cells, max_lines = surface(slot_int)
            if cells is None:
                # Check if it's a low-band address with a measured field budget
                low_cells = lowfield(slot_int)
                if low_cells is not None:
                    cells = low_cells
                else:
                    cells = 30
            
            # Check if it has multiple lines
            el = lines(text)
            if len(el) <= 1:
                continue
            
            # Try to fix it
            fixed = fix_string(text, cells)
            if fixed and fixed != text:
                fixes[addr] = (text, fixed)
    
    print(f'Found {len(fixes)} strings that could use fewer lines')
    
    if not fixes:
        print('Nothing to fix.')
        return 0
    
    # Show first 20 examples
    print('\nFirst 20 examples:')
    for addr, (old, new) in list(fixes.items())[:20]:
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
    
    # Read the file again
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
