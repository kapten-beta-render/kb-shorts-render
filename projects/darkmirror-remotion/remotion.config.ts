import {Config} from '@remotion/cli/config';
import fs from 'fs';
// Local box has a system Chrome; on CI (GitHub Actions) let Remotion use its own headless shell.
const localChrome = '/usr/bin/google-chrome';
if (fs.existsSync(localChrome)) {
  Config.setBrowserExecutable(localChrome);
}
Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
