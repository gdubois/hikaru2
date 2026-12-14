#!/usr/bin/env python3
"""Fix overflow violations by adding line breaks or shortening text.

Identifies strings that exceed the surface budget and suggests fixes.
"""
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from enwidth import surface, cols, lines, DEFAULT_BUDGET
from textfit import load_jp, load_en

SLOTS_PATH = os.path.join(ROOT, 'text', 'EN', 'slots.tsv')


def suggest_fix(addr, entext, budget):
    """Suggest a fix for a string that exceeds the budget."""
    slot_int = int(addr, 16)
    
    # Determine the surface budget
    cells, max_lines = surface(slot_int)
    if cells is None:
        cells = budget
    
    # Check current lines
    el = lines(entext)
    
    # If already has multiple lines, check each line
    if len(el) > 1:
        # Check which lines exceed the budget
        violations = []
        for i, line in enumerate(el):
            width = cols(line)
            if width > cells:
                violations.append((i, line, width))
        
        if violations:
            # Try to break the violating lines further
            suggestions = []
            for line_idx, line, width in violations:
                # Try breaking at spaces
                words = line.split()
                if len(words) > 1:
                    # Try to split into two lines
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
                    
                    if best_split:
                        suggestions.append((line_idx, best_split[0], best_split[1]))
            
            if suggestions:
                return suggestions
    
    else:
        # Single line, try to break it
        words = entext.split()
        if len(words) > 1:
            # Try to split into two lines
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
            
            if best_split:
                return [(0, best_split[0], best_split[1])]
    
    return None


def main():
    # Load the data
    jp = load_jp('text')
    en = load_en(SLOTS_PATH)
    
    fixes = []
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
            suggestion = suggest_fix(addr, entext, DEFAULT_BUDGET)
            if suggestion:
                fixes.append((addr, entext, suggestion, cells))
    
    print(f'Found {len(fixes)} strings that can be fixed by adding line breaks')
    
    if not fixes:
        print('Nothing to fix.')
        return 0
    
    # Show first 20 examples
    print('\nFirst 20 examples:')
    for addr, old, suggestion, cells in fixes[:20]:
        print(f'{addr} (budget: {cells} cells):')
        print(f'  Old: {old}')
        for line_idx, line1, line2 in suggestion:
            print(f'  New: {line1}↓{line2}')
        print()
    
    # For now, just show the suggestions
    # In a real implementation, we would apply these fixes
    print(f'\nTotal fixable: {len(fixes)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
