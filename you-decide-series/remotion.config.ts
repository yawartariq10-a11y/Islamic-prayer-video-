import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setJpegQuality(92);
// One tab: with several parallel tabs the headless (software GL) Chromium in this container
// dropped composited layers on some frames (the stairwell panel went black). Slower, but correct.
Config.setConcurrency(1);
// Uses the system Chromium when present (cloud container); otherwise Remotion downloads its own.
import {existsSync} from 'fs';
if (existsSync('/opt/pw-browsers/chromium')) {
  Config.setBrowserExecutable('/opt/pw-browsers/chromium');
}
