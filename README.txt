Development-pass draw used by the campaign v6 test runs.

devpass_draw.bundle is a git bundle of one branch, main:
  seed commit (freeze stand-in): d9185388f0c9763b906e29b0e9d707b37b05fed2
  draw commit (DRAW_REHEARSAL2.json): 6e3a60cc7f2126e1ed9c09757a33407d2408c0f4 (only parent: the seed commit)

Development seeds already used (machines K01 and K06): 27574 31575 41367 49255 61584 63844 66881 82286.
They must join rehearsal 2's exclusion list, with 10 S + 0..3.

Restore:
  git bundle verify devpass_draw.bundle
  git clone --bare devpass_draw.bundle remote.git
Then remote.git's main is 6e3a60cc; draw_v6.check("rehearsal2", remote.git, d9185388..., 6e3a60cc...) recomputes the draw byte for byte.
