"""PythonAnywhere WSGI template for NamoLead.

Paste this into the WSGI file linked from PythonAnywhere's Web tab, replacing
USERNAME with your PythonAnywhere username. Do not edit namolead/wsgi.py for
PythonAnywhere; the platform ignores it.
"""

import os
import sys

path = "/home/USERNAME/namolead"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["DJANGO_SETTINGS_MODULE"] = "namolead.settings"

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
