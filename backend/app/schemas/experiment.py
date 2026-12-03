from pydantic import BaseModel, Field
class ExperimentCreate(BaseModel):
    dataset_id: int
    name: str = Field(default="Classification experiment", max_length=200)
    target_column: str
    algorithms: list[str] = Field(min_length=1, max_length=3)
    test_size: float = Field(default=.2, gt=0.05, lt=.5)
    random_state: int = 42
