from pydantic import BaseModel, Field

class RepositoryInspectRequest(BaseModel):
    repository_path: str = Field(min_length=1, max_length=240, description="Path relative to the configured CodePilot workspace root.", examples=["buggy_discount"])


class RepositoryAnalyzeRequest(BaseModel):
    repository_path: str = Field(min_length=1, max_length=240, description="Path relative to the configured CodePilot workspace root.", examples=["buggy_discount"])


class RepositoryTestRequest(BaseModel):
    repository_path: str = Field(min_length=1, max_length=240, description="Path relative to the configured CodePilot workspace root.", examples=["buggy_discount"])


class RepositoryRepairRequest(BaseModel):
    repository_path: str = Field(min_length=1, max_length=240, description="Path relative to the configured CodePilot workspace root.", examples=["buggy_discount"])


class RepositoryPatchRequest(BaseModel):
    repository_path: str = Field(min_length=1, max_length=240, description="Path relative to the configured CodePilot workspace root.")
    patch: str = Field(min_length=1, max_length=100000, description="Unified Git diff to validate and test on a disposable copy.")
