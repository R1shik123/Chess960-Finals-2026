# Worker files (improver chats, docs/prompts/IMPROVER.md)

One file per claimed track, named after the track: T1-safety.md, T2-speed.md, T3-eval.md, T4-finals.md,
T5-endgame.md. Only the chat that created a file edits it. Creating it is the claim; git push decides ties.
Owners (A1-A3, B1, B2) read these files; nothing here is merged until an owner takes it.

Template:

    # <track>
    chat: <4 hex you chose>      started: <UTC>      status: active | waiting for test | frozen | released
    ## Pre-registered (before measuring)
    - <hypothesis> | <setting> | <check> | <threshold>
    ## Trials (every one, failures too)
    - <date UTC> <branch@sha> <command> -> <numbers> -> <verdict>
    ## Ready for owners
    - <branch@sha>: <change>. Evidence: <numbers>. Decision test: <exact farm command>. Risk: <one line>.
    ## Asks
    - <one line per open request>
