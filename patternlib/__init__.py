"""Shared library for the SuMR facade pattern: one data model, several adapters.

Geometry is frozen, composition is data, presentation is a renderer. This
package loads the accepted records read-only, verifies them, maps face-local
coordinates to module and world space, and exports placement data for Revit.
It never writes inside inputs/, reference/ or any other protected tree.

The generators under scripts/ remain the canonical reproduction route; this
package reads their committed outputs and does not recompute composition.
"""

__version__ = '0.1.0'

STATUS = 'PRELIMINARY / NOT NSF COLOUR APPROVAL / NOT FOR PRODUCTION'
