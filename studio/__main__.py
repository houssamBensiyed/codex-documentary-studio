import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

from . import assets, direction, execution, opengameart, plan, routing, speed
from .codex_host import CodexHost, CodexHostError


def init(root, args):
    plan.require(not root.exists(), "Choose a new project directory")
    plan.require(
        math.isfinite(args.minutes) and args.minutes * 60 * 24 >= 1, "Use at least one frame"
    )
    plan.require(args.topic.strip(), "Give this project a topic")
    root.mkdir(parents=True)
    for sub in ("shots", "voice", "audio", "out", "icons"):
        (root / sub).mkdir()
    plan.save(
        root / "film.json",
        {
            "title": args.topic,
            "audience": "Adults 35+, TV",
            "target_seconds": round(args.minutes * 60 * 24) / 24,
            "fps": 24,
            "illustration_style": "Cut paper, dark ink and one warm accent, legible silhouettes",
            "sections": [],
        },
    )
    for k in (*plan.STAGES, "shots"):
        plan.save(root / (k + ".json"), [])
    print("Write timed sections to", root / "film.json")


def main():
    parser = argparse.ArgumentParser(prog="python -m studio")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser(
        "pyramid", help="List all categories, groups and individual production techniques"
    )
    routes = sub.add_parser("routes", help="Inspect specialist profiles and available models")
    routes.add_argument("--live", action="store_true", help="Query local Codex without running inference")
    run = sub.add_parser("run", help="Launch model-checked scene production through Codex")
    run.add_argument("project", type=Path)
    run.add_argument("stage", choices=execution.STAGES)
    run.add_argument("--shot", action="append", help="Limit build or review to a shot (repeatable)")
    for cmd, helptext in {
        "compare": "Create a local side-by-side visual review comparison",
        "dispatch": "Batch approved scene briefs by worker, optionally for specific shots",
        "references": "Plan Pinterest searches or explicitly fetch a bounded video batch",
        "sound-review": "Request independent Astra review before sealing selections",
        "scene-review": "Submit a complete scene plan for independent preproduction review",
        "visual-review": "Compare rendered shots with moving references before picture assembly",
        "clearance": "Check current scene approval before producing picture",
        "init": "Start an empty production",
        "check": "Validate editorial decisions without calling a provider",
        "briefs": "Create music and effects shopping sheets",
        "find-audio": "Search OpenGameArt for a music or effects cue after screening",
        "audition": "Compare music under speech or an effect over the score in stereo and mono",
        "voice": "Generate missing Gemini takes, one request per section",
        "seal": "Record an approved handoff, with source hashes",
        "picture": "Build the narrated picture cut for music spotting",
        "preview": "Build the scored picture cut for SFX spotting",
        "artwork": "List or fulfil scene artwork and separately editable GPT Image layers",
        "icons": "Compatibility alias for artwork",
        "mix": "Balance speech, music and effects and report weak passages",
        "captions": "Export a draft or manually aligned captions",
        "export": "Export two 1080p review candidates and prepare independent reviewer assignments",
        "verify": "Validate playback reviews and write timecoded fixes for workers",
        "replay": "Extract one review item with two seconds of context on either side",
        "status": "Show stale handoffs",
    }.items():
        p = sub.add_parser(cmd, help=helptext)
        p.add_argument("project", type=Path)
        if cmd == "compare":
            p.add_argument("--shot", required=True)
            p.add_argument("--choice", required=True, type=int)
        if cmd == "references":
            p.add_argument("--fetch", action="store_true")
            p.add_argument("--max-usd", type=float)
            p.add_argument("--limit", type=int, default=6)
            p.add_argument("--shot", action="append")
        if cmd == "sound-review":
            p.add_argument("kind", choices=opengameart.KINDS)
        if cmd == "visual-review":
            g = p.add_mutually_exclusive_group()
            g.add_argument("--submit", action="store_true", help="Process Astra's completed review")
            g.add_argument("--shot", action="append", help="Add a ready shot (repeatable)")
        if cmd == "dispatch":
            p.add_argument("--corrections", action="store_true", help="Dispatch submitted visual review corrections")
            p.add_argument(
                "--shot", action="append", help="Limit a repair to this shot (repeatable)"
            )
        if cmd == "replay":
            p.add_argument("item")
        if cmd == "init":
            p.add_argument("--topic", required=True)
            p.add_argument("--minutes", type=float, default=20)
        if cmd == "briefs":
            p.add_argument("--music-only", action="store_true")
        if cmd == "find-audio":
            p.add_argument("kind", choices=opengameart.KINDS)
            p.add_argument("cue")
            p.add_argument("--refresh", action="store_true")
        if cmd == "audition":
            p.add_argument("--sfx", action="store_true", help="Audition effects against Scored.mp4")
            p.add_argument("cue")
            p.add_argument("file", help="Path relative to the project")
            p.add_argument("--offset", type=float, default=0)
        if cmd == "voice":
            p.add_argument("--only", metavar="SECTION")
        if cmd == "check":
            p.add_argument("--through", choices=plan.STAGES, default="sfx")
        if cmd == "seal":
            p.add_argument("stage", choices=plan.STAGES)
        if cmd in ("artwork", "icons"):
            p.add_argument("--shot")
            g = p.add_mutually_exclusive_group()
            g.add_argument(
                "--generate", action="store_true", help="Call the image API for pending jobs only"
            )
            g.add_argument("--import-png", nargs=2, metavar=("KEY", "PNG"))
            p.add_argument("--model")
    p = sub.add_parser("inspect", help="Measure a candidate before selecting an excerpt")
    p.add_argument("audio", type=Path)
    p.add_argument("--offset", type=float, default=0)
    p.add_argument("--seconds", type=float, default=20)
    args = parser.parse_args()
    try:
        if args.cmd == "routes":
            info = routing.profiles()
            if args.live:
                with CodexHost() as host:
                    catalog = host.models()
                info = {"profiles": info, "astra": direction.MODEL,
                        "astra_listed": any(m["model"] == direction.MODEL for m in catalog),
                        "eligible_workers": {e: speed.eligible(catalog, e) for e in ("low", "medium")}}
            print(json.dumps(info, indent=2))
            return
        if args.cmd == "pyramid":
            direction.describe()
            return
        if args.cmd in ("audition", "inspect", "mix"):
            from . import sound
        if args.cmd in ("captions", "picture", "preview", "export"):
            from .export import captions, export, picture, preview
        if args.cmd in ("status", "verify", "replay"):
            from . import review
        if args.cmd == "inspect":
            print(
                json.dumps(
                    sound.measure(sound.decode(args.audio, args.offset, args.seconds)), indent=2
                )
            )
            return
        root = args.project.resolve()
        match args.cmd:
            case "run":
                with CodexHost(timeout=3600) as host:
                    execution.run(root, args.stage, host, args.shot)
            case "compare":
                from .compare import compare

                compare(root, args.shot, args.choice)
            case "dispatch":
                dispatch = routing.dispatch_corrections if args.corrections else routing.dispatch
                print(json.dumps(dispatch(root, args.shot), indent=2))
            case "references":
                from .references import collect

                print(json.dumps(collect(root, fetch=args.fetch, max_usd=args.max_usd,
                                         limit=args.limit, only=args.shot), indent=2))
            case "sound-review":
                from .sound_review import prepare

                prepare(root, args.kind)
            case "scene-review":
                direction.prepare(root)
            case "visual-review":
                from . import visual_review

                if args.submit:
                    visual_review.clearance(root, submit=True)
                else:
                    visual_review.prepare(root, args.shot)
            case "clearance":
                plan.locked(root, "techniques")
                print("Scene plan approved for visual production")
            case "init":
                init(root, args)
            case "check":
                coverage = plan.validate(root, args.through)
                print(
                    f"Plan valid through {args.through}."
                    + (f" Score coverage {coverage:.1%}" if coverage is not None else "")
                )
            case "briefs":
                plan.briefs(root, args.music_only)
            case "audition":
                sound.audition(root, args.cue, args.file, args.offset, sfx=args.sfx)
            case "find-audio":
                print(
                    json.dumps(opengameart.find(root, args.kind, args.cue, args.refresh), indent=2)
                )
            case "voice":
                assets.narrate(root, args.only)
            case "seal":
                plan.seal(root, args.stage)
            case "picture":
                picture(root)
            case "preview":
                preview(root)
            case "mix":
                sound.mix(root)
            case "artwork" | "icons":
                assets.artwork(root, args.generate, args.import_png, args.model, args.shot)
            case "verify":
                review.verify(root)
            case "replay":
                review.replay(root, args.item)
            case "export":
                export(root)
            case "captions":
                (root / "out").mkdir(exist_ok=True)
                captions(root, plan.film(root))
            case "status":
                from . import visual_review

                if (root / "direction/current.json").is_file():
                    folder, _ = direction.current(root)
                    print("Scene review folder", folder)
                    if (folder / "result.json").exists():
                        state = plan.read(folder, "result")
                        if state["pending"]:
                            print("Pending scene reviews:", ", ".join(state["pending"]))
                        if state["requests"]:
                            print("Return to scene_director:", folder / "corrections.csv")
                    else:
                        print("Awaiting independent scene review and submission")
                if (root / "visual-review/current.json").is_file():
                    try:
                        folder, _ = visual_review.current(root)
                        print("Visual review folder", folder)
                        if (folder / "result.json").exists():
                            state = plan.read(folder, "result")
                            if state["requests"]:
                                print("Return to visual workers", folder / "corrections.csv")
                            for sid, reason in state["pending"].items():
                                print(sid, reason)
                        visual_review.clearance(root)
                    except (ValueError, KeyError, FileNotFoundError) as error:
                        print("Visual review pending or changed.", error)
                    else:
                        print("Rendered shots approved")
                for stage in plan.STAGES:
                    try:
                        plan.locked(root, stage)
                    except (ValueError, KeyError, FileNotFoundError):
                        print(stage, "pending or changed")
                    else:
                        print(stage, "reviewed")
                if (root / "reviews/current.json").exists():
                    try:
                        verdict, directory = review.status(root)
                        print("Final review", verdict, directory)
                    except (ValueError, KeyError, FileNotFoundError):
                        print("Final review stale. Re-export the film.")
    except (ValueError, KeyError, TypeError, OSError, CodexHostError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        sys.exit(f"studio: {error}")


if __name__ == "__main__":
    main()
