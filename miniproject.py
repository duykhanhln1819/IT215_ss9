from datetime import datetime, timezone
from typing import Optional, Any

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict

app = FastAPI(
    title="Team Task Manager API",
    version="1.0"
)


tasks_db = [
    {
        "id": 1,
        "title": "Thiet ke database Shop AI",
        "description": "Xay dung bang va toi uu index",
        "assignee": "QuyDev",
        "priority": 1,
        "status": "todo",
        "created_at": "2026-07-01T09:00:00Z"
    },
    {
        "id": 2,
        "title": "Code bo API Authen",
        "description": "Trien khai filter verify JWT token",
        "assignee": "FixerQ",
        "priority": 2,
        "status": "done",
        "created_at": "2026-07-01T10:00:00Z"
    }
]


def current_time():
    return datetime.now(timezone.utc).isoformat()


def response_envelope(
        status_code: int,
        message: str,
        data: Any,
        error: Any,
        path: str
):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": current_time(),
        "path": path
    }


class TaskCreateSchema(BaseModel):

    title: str = Field(..., min_length=3, max_length=100)

    description: str = Field(..., min_length=1)

    assignee: str = Field(..., min_length=1)

    priority: int = Field(..., ge=1, le=5)

    model_config = ConfigDict(str_strip_whitespace=True)


class TaskStatusUpdateSchema(BaseModel):

    status: str = Field(...)



@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):

    return JSONResponse(
        status_code=422,
        content=response_envelope(
            422,
            "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            None,
            "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            request.url.path
        )
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):

    return JSONResponse(
        status_code=500,
        content=response_envelope(
            500,
            "Lỗi hệ thống!",
            None,
            "ERR-500: Internal Server Error",
            request.url.path
        )
    )


@app.get("/tasks")
def get_all_tasks(request: Request, status: Optional[str] = None):

    result = tasks_db

    if status:
        result = [task for task in tasks_db if task["status"] == status]

    return response_envelope(
        200,
        "Lấy danh sách công việc thành công!",
        result,
        None,
        request.url.path
    )

@app.post("/tasks", status_code=201)
def create_task(request: Request, task_in: TaskCreateSchema):

    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                    "error": "ERR-TASK-01: Task conflict: Title field duplicates an existing record."
                }
            )

    new_id = max([task["id"] for task in tasks_db], default=0) + 1

    new_task = {
        "id": new_id,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": current_time()
    }

    tasks_db.append(new_task)

    return response_envelope(
        201,
        "Khởi tạo công việc mới thành công!",
        new_task,
        None,
        request.url.path
    )


@app.put("/tasks/{task_id}")
def update_task_status(
        task_id: int,
        request: Request,
        status_in: TaskStatusUpdateSchema
):

    for task in tasks_db:

        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Lỗi: Không thể cập nhật công việc đã hoàn thành!",
                        "error": "ERR-TASK-04: Task already completed."
                    }
                )

            task["status"] = status_in.status

            return response_envelope(
                200,
                "Cập nhật tiến độ công việc thành công!",
                task,
                None,
                request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Không tìm thấy công việc!",
            "error": "ERR-TASK-03: Task not found."
        }
    )


def calculate_team_metrics():

    total_tasks = len(tasks_db)

    completed_tasks = len(
        [task for task in tasks_db if task["status"] == "done"]
    )

    completion_rate = (
        completed_tasks / total_tasks * 100
        if total_tasks
        else 0
    )

    return (
        total_tasks,
        completed_tasks,
        round(completion_rate, 2)
    )

@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics(request: Request):

    total, completed, rate = calculate_team_metrics()

    return response_envelope(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        {
            "total_tasks": total,
            "completed_tasks": completed,
            "completion_rate_percentage": rate
        },
        None,
        request.url.path
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):

    return JSONResponse(
        status_code=exc.status_code,
        content=response_envelope(
            exc.status_code,
            exc.detail["message"],
            None,
            exc.detail["error"],
            request.url.path
        )
    )