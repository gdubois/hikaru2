#!/usr/bin/env python3
"""Fix unnecessary line breaks in English text.

Finds strings where English has ↓ markers but the text would fit on one line
within the surface budget, and removes the unnecessary breaks.
"""
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from enwidth import surface, cols
from textfit import load_jp, load_en

SLOTS_PATH = os.path.join(ROOT, 'text', 'EN', 'slots.tsv')


def should_fix(addr, entext):
    """Check if this string has unnecessary line breaks that should be fixed."""
    slot_int = int(addr, 16)
    
    # Skip strings with % tokens (dynamic width)
    if '%' in entext:
        return False, None
    
    # Determine the surface budget
    cells, max_lines = surface(slot_int)
    if cells is None:
        # Unknown surface, use conservative 22 cells
        cells = 22
    
    # Check if it has multiple lines
    if '\u2193' not in entext:
        return False, None
    
    # Calculate width without the ↓ markers
    fixed = entext.replace('\u2193', ' ')
    # Clean up double spaces and trailing/leading spaces
    while '  ' in fixed:
        fixed = fixed.replace('  ', ' ')
    fixed = fixed.strip()
    
    # Check if it would fit on one line
    width = cols(fixed)
    if width <= cells:
        return True, fixed
    
    return False, None


def main():
    # Load the data
    jp = load_jp('text')
    en = load_en(SLOTS_PATH)
    
    fixes = []
    for addr, (stream, jptext) in jp.items():
        if addr not in en:
            continue
        
        entext = en[addr]
        should, fixed = should_fix(addr, entext)
        
        if should:
            fixes.append((addr, entext, fixed))
    
    print(f'Found {len(fixes)} strings with unnecessary line breaks')
    
    if not fixes:
        print('Nothing to fix.')
        return 0
    
    # Show first 20 examples
    print('\nFirst 20 examples:')
    for addr, old, new in fixes[:20]:
        print(f'{addr}:')
        print(f'  Old: {old}')
        print(f'  New: {new}')
        print()
    
    # Ask for confirmation (skip if --yes flag is provided)
    if '--yes' not in sys.argv:
        response = input(f'\nApply {len(fixes)} fixes to {SLOTS_PATH}? [y/N] ')
        if response.lower() != 'y':
            print('Aborted.')
            return 1
    
    # Read the file
    with open(SLOTS_PATH, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # Build a map of fixes
    fix_map = {addr: (old, new) for addr, old, new in fixes}
    
    # Apply fixes
    changed = 0
    new_lines = []
    for line in lines:
        if line.startswith('#') or '\t' not in line:
            new_lines.append(line)
            continue
        
        addr, text = line.rstrip('\n').split('\t', 1)
        if addr in fix_map:
            old, new = fix_map[addr]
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
