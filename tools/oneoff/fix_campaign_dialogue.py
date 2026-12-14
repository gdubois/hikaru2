#!/usr/bin/env python3
"""Fix campaign story dialogue strings to fit in 2 lines."""
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from enwidth import cols, surface

SLOTS_PATH = os.path.join(ROOT, 'text', 'EN', 'slots.tsv')

# The 10 strings that need fixing
FIX_ADDRS = {
    0x702B48, 0x702BA4, 0x702BC4, 0x702BE4, 0x702CF4,
    0x702D68, 0x702E18, 0x702ED0, 0x702EF0, 0x702F10
}


def find_best_2line_split(text, cells):
    """Find the best split to fit text into 2 lines, each <= cells."""
    words = text.split()
    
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


def main():
    fixes = {}
    
    with open(SLOTS_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            if line.startswith('#') or '\t' not in line:
                continue
            
            addr, text = line.rstrip('\n').split('\t', 1)
            slot_int = int(addr, 16)
            
            if slot_int not in FIX_ADDRS:
                continue
            
            # Get the surface budget (should be 30 cells, 2 lines)
            cells, max_lines = surface(slot_int)
            if cells is None:
                cells = 30
            
            # Current text has 3+ lines, need to reduce to 2
            current_lines = text.split('↓')
            if len(current_lines) <= 2:
                continue
            
            # Remove existing line breaks and find best 2-line split
            full_text = ' '.join(current_lines)
            split = find_best_2line_split(full_text, cells)
            
            if split:
                fixes[addr] = (text, f'{split[0]}↓{split[1]}')
            else:
                print(f'WARNING: Could not find 2-line split for {addr}')
                print(f'  Text: {full_text}')
    
    print(f'Found {len(fixes)} fixes')
    
    for addr, (old, new) in fixes.items():
        print(f'\n{addr}:')
        print(f'  Old: {old}')
        print(f'  New: {new}')
    
    if '--yes' not in sys.argv:
        response = input(f'\nApply {len(fixes)} fixes? [y/N] ')
        if response.lower() != 'y':
            print('Aborted.')
            return 1
    
    # Apply fixes
    with open(SLOTS_PATH, 'r', encoding='utf-8') as f:
        file_lines = f.readlines()
    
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
    
    with open(SLOTS_PATH, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f'\nApplied {changed} fixes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
