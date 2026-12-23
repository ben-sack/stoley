"""Where the shared source assets live. Every worktree reads the same folder: AH_ASSETS, default ~/Projects/stoley-assets."""
import os
ASSETS = os.path.abspath(os.path.expanduser(os.environ.get('AH_ASSETS') or '~/Projects/stoley-assets'))
