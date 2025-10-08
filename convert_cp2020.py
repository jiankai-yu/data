#!/usr/bin/env python3

"""
Convert ENDF/B-VIII.0 ACE data from LANL into an HDF5 library
that can be used by OpenMC. This assumes that you have a directory containing
subdirectories 'Lib80x' and 'ENDF80SaB'.
"""

import argparse
from collections import defaultdict
from pathlib import Path
import sys

import openmc.data


# Make sure Python version is sufficient
assert sys.version_info >= (3, 6), "Python 3.6+ is required"



class CustomFormatter(argparse.ArgumentDefaultsHelpFormatter,
                      argparse.RawDescriptionHelpFormatter):
    pass


parser = argparse.ArgumentParser(
    description=__doc__,
    formatter_class=CustomFormatter
)
parser.add_argument('-d', '--destination', type=Path, default=Path('cp2020_hdf5'),
                    help='Directory to create new library in')
parser.add_argument('--libver', choices=['earliest', 'latest'],
                    default='earliest', help="Output HDF5 versioning. Use "
                    "'earliest' for backwards compatibility or 'latest' for "
                    "performance")
parser.add_argument('datadir', type=Path, default=Path('CP2020'),
                    help='Directory containing CP2020 Library')

args = parser.parse_args()


def main():

    assert args.datadir.is_dir()
    # Get a list of all ACE files
    lib80x_p = list(args.datadir.glob('CP2020/*.*h'))
    lib80x_d = list(args.datadir.glob('CP2020/*.*o'))
    lib80x_t = list(args.datadir.glob('CP2020/*.*r'))
    lib80x_h = list(args.datadir.glob('CP2020/*.*s'))
    lib80x_a = list(args.datadir.glob('CP2020/*.*a'))
    
    # Group together tables for the same nuclide
    tables = defaultdict(list)
    for p in sorted(lib80x_p + lib80x_d + lib80x_t + lib80x_h + lib80x_a):
        tables[p.stem].append(p)

    # Create output directory if it doesn't exist
    args.destination.mkdir(parents=True, exist_ok=True)

    library = openmc.data.DataLibrary()

    for name, paths in sorted(tables.items()):
        # Convert first temperature for the table
        p = paths[0]
        print(f'Converting: {p}')
        if p.name.endswith('h'):
            data = openmc.data.IncidentProton.from_ace(p)
            h5_file = args.destination / f'proton/{data.name}.h5'
        elif p.name.endswith('o'):
            data = openmc.data.IncidentDeuteron.from_ace(p)
            h5_file = args.destination / f'deuteron/{data.name}.h5'
        elif p.name.endswith('r'):
            data = openmc.data.IncidentTriton.from_ace(p)
            h5_file = args.destination / f'triton/{data.name}.h5'
        elif p.name.endswith('s'):
            data = openmc.data.IncidentHelium3.from_ace(p)
            h5_file = args.destination / f'helium3/{data.name}.h5'
        elif p.name.endswith('a'):
            data = openmc.data.IncidentAlpha.from_ace(p)
            h5_file = args.destination / f'alpha/{data.name}.h5'

        # Export HDF5 file
        
        print(f'Writing {h5_file}...')
        data.export_to_hdf5(h5_file, 'w', libver=args.libver)

        # Register with library
        library.register_file(h5_file)

    # Write cross_sections.xml
    library.export_to_xml(args.destination / 'cross_sections.xml')


if __name__ == '__main__':
    main()
