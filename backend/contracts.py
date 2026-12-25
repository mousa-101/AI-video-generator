"""Public input types. The model never receives filesystem paths."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{32}$")]
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=800)
]
Operation = Literal["motion", "T2V", "I2V", "V2V"]
Mode = Literal["auto", "hybrid", "programmatic", "generative"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class Project(Contract):
    idea: Text
    duration_ms: int = Field(default=12000, ge=3000, le=120000)
    count: int = Field(default=2, ge=1, le=8)
    language: Literal["en", "ar"] = "en"
    aspect_ratio: Literal["16:9", "9:16", "1:1"] = "16:9"
    mode: Mode = "auto"

    @model_validator(mode="after")
    def enough_time(self):
        if self.duration_ms < self.count * 1500:
            raise ValueError("Allocate at least 1500 ms per scene")
        return self


class Bar(Contract):
    label: str = Field(min_length=1, max_length=18)
    value: float = Field(ge=0, le=999999, allow_inf_nan=False, multiple_of=0.01)


class Scene(Contract):
    scene_id: int = Field(ge=1, le=8)
    duration_ms: int = Field(ge=500, le=120000)
    script: Text
    visual_prompt: Text
    narration: str = Field(max_length=420)
    audio_cues: list[Text] = Field(default_factory=list, max_length=5)
    track: Literal["A", "B"]
    operation: Operation
    asset_ids: list[Identifier] = Field(default_factory=list, max_length=1)
    depends_on: list[int] = Field(default_factory=list, max_length=7)
    camera: Literal["static", "pan", "zoom"] = "static"
    presentation: Literal["kinetic", "slide", "chart", "steps"] = "kinetic"
    bars: list[Bar] = Field(default_factory=list, max_length=5)
    steps: list[Annotated[str, StringConstraints(min_length=1, max_length=30)]] = Field(
        default_factory=list, max_length=4
    )
    seed: int = Field(default=0, ge=0, le=2147483647)

    @model_validator(mode="after")
    def check_graphics(self):
        if self.track == "B" and self.presentation != "kinetic":
            raise ValueError("Layouts apply to motion scenes")
        if bool(self.bars) != (self.presentation == "chart") or bool(self.steps) != (
            self.presentation == "steps"
        ):
            raise ValueError("Charts need bars and step layouts need steps")
        return self


class Plan(Contract):
    project_id: Identifier
    revision: int = Field(ge=1)
    title: Text
    language: Literal["en", "ar"]
    aspect_ratio: Literal["16:9", "9:16", "1:1"]
    duration_ms: int = Field(ge=3000, le=120000)
    mode: Mode
    scenes: list[Scene] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def consistent(self):
        if self.duration_ms != sum(s.duration_ms for s in self.scenes):
            raise ValueError("Scene durations must add up to the project duration")
        seen = set()
        for s in self.scenes:
            if s.scene_id in seen or not set(s.depends_on) <= seen:
                raise ValueError("Use distinct IDs and only previous dependencies")
            seen.add(s.scene_id)
            if s.track != ("A" if s.operation == "motion" else "B"):
                raise ValueError("Track does not match the requested operation")
            if (self.mode == "generative" and s.track == "A") or (
                self.mode == "programmatic" and s.track == "B"
            ):
                raise ValueError("Scene conflicts with forced mode")
            if len(s.asset_ids) != int(s.operation in ("I2V", "V2V")):
                raise ValueError("Only I2V and V2V require one source asset")
        return self


class Revision(Contract):
    revision: int = Field(ge=1)


class JobRequest(Revision):
    project_id: Identifier
    request_key: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    # Empty clips render the approved storyboard. Fallback requires a separate opt-in.
    allow_fallback: bool = False
    clips: list[Identifier] = Field(default_factory=list, max_length=8)
    voice: Literal["flite", "kokoro", "off"] = "kokoro"
    captions: Literal["soft", "burn", "off"] = "soft"
    soundtrack: Identifier | None = None
    regenerate: int | None = Field(default=None, ge=1, le=8)


class Problem(Exception):
    def __init__(self, message: str, code: int = 422):
        super().__init__(message)
        self.code = code
