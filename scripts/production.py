"""Management commands using the external production configuration."""
import os
from pathlib import Path
import sys

root=Path(__file__).resolve().parent.parent
config=Path(os.environ.get('BANKI_ENV_FILE','/etc/banki-web.env'))
if not config.is_file():
    raise SystemExit('Hiányzik: '+str(config))
os.environ['BANKI_ENV_FILE']=str(config)
os.environ['DEBUG']='0'
os.environ['DJANGO_SETTINGS_MODULE']='config.settings'
sys.path.insert(0,str(root))
os.chdir(root)
from django.core.management import execute_from_command_line
execute_from_command_line([str(root/'manage.py'),*sys.argv[1:]])
