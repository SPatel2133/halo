# Demo video

Built with Playwright and Remotion. The output is `project/writeup/space/canary_shield_demo.mp4`, which is served from the Hugging Face Space (https://theelunar-canary-shield.static.hf.space/canary_shield_demo.mp4) and kept out of git because the competition caps files at 10 MB.

```bash
npm install
node record.mjs        # captures explorer states and `verify` output into public/footage/
npx remotion render src/index.ts Demo out/canary_shield_demo.mp4 --crf=20
./mix.sh               # adds public/audio/ music and cues -> out/canary_shield_demo_audio.mp4
```

The chart data in `src/data.json` comes from `writeup/space/explorer.json` and the released outcomes.
`music_v4.mp3` was generated with ElevenLabs. The three sound cues were also generated with ElevenLabs.
