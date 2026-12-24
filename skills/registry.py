"""Translate user-approved scene descriptions into typed worker inputs."""

from backend.contracts import Plan, Scene, Problem, Project
from backend.director import Draft, write_script
from pipeline.media import narrate, assemble


def storyboard(
    project_id: str, project: Project, draft: Draft, assets: dict, revision: int
):
    length, remainder = divmod(project.duration_ms, project.count)
    scenes = []
    for index, shot in enumerate(draft.scenes):
        ids = []
        if shot.operation in ("I2V", "V2V"):
            kind = "image" if shot.operation == "I2V" else "video"
            matches = [k for k, v in assets.items() if v["kind"] == kind]
            if not matches:
                raise Problem("Selected reference type is unavailable")
            ids = [matches[0]]
        scenes.append(
            Scene(
                scene_id=index + 1,
                duration_ms=length + int(index < remainder),
                script=shot.script,
                visual_prompt=shot.visual_prompt,
                narration=shot.narration,
                audio_cues=[shot.audio_cue] if shot.audio_cue else [],
                asset_ids=ids,
                track="A" if shot.operation == "motion" else "B",
                operation=shot.operation,
                seed=71 + index,
            )
        )
    return Plan(
        project_id=project_id,
        revision=revision,
        title=draft.title,
        mode=project.mode,
        language=project.language,
        aspect_ratio=project.aspect_ratio,
        duration_ms=project.duration_ms,
        scenes=scenes,
    )


def motion(scene: Scene):
    if scene.operation != "motion":
        raise Problem("Expected motion operation")
    return {
        "engine": "timeline",
        "layers": [
            {
                "kind": "title",
                "text": scene.script,
                "start_ms": 0,
                "end_ms": scene.duration_ms,
                "animation": scene.camera,
            }
        ],
        "description": scene.visual_prompt,
    }


def diffusion(scene: Scene):
    if scene.track != "B":
        raise Problem("Expected a generative scene")
    model = (
        "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
        if scene.operation == "T2V"
        else "Wan-AI/Wan2.1-VACE-1.3B-diffusers"
    )
    return {
        "engine": "diffusers",
        "model": model,
        "prompt": scene.visual_prompt,
        "seed": scene.seed,
        "camera": scene.camera,
        "inputs": scene.asset_ids,
        "conditioning": {"T2V": "text", "I2V": "first_frame", "V2V": "source_video"}[
            scene.operation
        ],
    }


def route(plan: Plan, assets: dict):
    commands = []
    for scene in plan.scenes:
        for key in scene.asset_ids:
            kind = "image" if scene.operation == "I2V" else "video"
            if assets.get(key, {}).get("kind") != kind:
                raise Problem(f"Invalid {kind} reference for scene {scene.scene_id}")
        skill = "code_animation_skill" if scene.track == "A" else "ai_video_gen_skill"
        commands.append(
            {
                "scene_id": scene.scene_id,
                "track": scene.track,
                "operation": scene.operation,
                "duration_ms": scene.duration_ms,
                "aspect_ratio": plan.aspect_ratio,
                "depends_on": scene.depends_on,
                "skill": skill,
                "payload": SKILLS[skill](scene),
            }
        )
    return commands


SKILLS = {
    "script_writer_skill": write_script,
    "storyboard_skill": storyboard,
    "track_router_skill": route,
    "code_animation_skill": motion,
    "ai_video_gen_skill": diffusion,
    "tts_narration_skill": narrate,
    "ffmpeg_assembler_skill": assemble,
}
