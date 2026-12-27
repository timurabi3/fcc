"""Round-trip a random value through FCC's installed Windows provider key store."""
import asyncio
import base64
import os
from pathlib import Path
import runpy
import secrets
import sys

home = Path(os.environ["USERPROFILE"])
assert os.name == 'nt' and not (home / '.config').exists()
service = runpy.run_path(sys.argv[1])
assert service['DATA'] == home / '.config' / 'fcc-studio'
value = secrets.token_hex(32)
asyncio.run(service['provider'](dict(provider='deepseek', route='deepseek/local-test', key=value)))
cfg = service['config']()
assert 'DEEPSEEK_API_KEY' not in cfg
assert value not in service['ENV'].read_text()
assert service['seal'](base64.b64decode(cfg['FCC_DPAPI_DEEPSEEK_API_KEY']), True) == value.encode()
