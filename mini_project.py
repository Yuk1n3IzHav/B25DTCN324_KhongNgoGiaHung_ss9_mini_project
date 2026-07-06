from datetime import datetime

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI()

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
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%SZ")


def response(status_code, message, data, error, path):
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

    @classmethod
    def validate_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Không được để trống")
        return value


class TaskStatusUpdateSchema(BaseModel):
    status: str


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=response(
            422,
            "Lỗi: Dữ liệu đầu vào không hợp lệ hoặc sai định dạng quy định!",
            None,
            "ERR-VAL-422: Validation error at Request Body fields constraint layout.",
            request.url.path
        )
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=response(
            exc.status_code,
            exc.detail["message"],
            None,
            exc.detail["error"],
            request.url.path
        )
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=response(
            500,
            "Lỗi hệ thống nội bộ!",
            None,
            "ERR-500: Internal Server Error.",
            request.url.path
        )
    )


def calculate_team_metrics():
    total_tasks = len(tasks_db)
    completed_tasks = sum(task["status"] == "done" for task in tasks_db)

    if total_tasks == 0:
        completion_rate = 0
    else:
        completion_rate = round(completed_tasks / total_tasks * 100, 2)

    return total_tasks, completed_tasks, completion_rate


@app.get("/tasks")
def get_all_tasks(request: Request, status: str | None = None):
    data = tasks_db

    if status:
        data = [task for task in tasks_db if task["status"] == status]

    return response(
        200,
        "Lấy danh sách công việc thành công!",
        data,
        None,
        request.url.path
    )


@app.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(task_in: TaskCreateSchema, request: Request):
    for task in tasks_db:
        if task["title"] == task_in.title:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Lỗi: Tiêu đề công việc này đã tồn tại trong nhóm!",
                    "error": "ERR-TASK-01: Task conflict: Title field duplicates an existing record."
                }
            )

    new_task = {
        "id": max([task["id"] for task in tasks_db], default=0) + 1,
        "title": task_in.title,
        "description": task_in.description,
        "assignee": task_in.assignee,
        "priority": task_in.priority,
        "status": "todo",
        "created_at": current_time()
    }

    tasks_db.append(new_task)

    return response(
        201,
        "Khởi tạo công việc mới thành công!",
        new_task,
        None,
        request.url.path
    )


@app.put("/tasks/{task_id}")
def update_task_status(task_id: int, status_in: TaskStatusUpdateSchema, request: Request):
    for task in tasks_db:
        if task["id"] == task_id:

            if task["status"] == "done":
                raise HTTPException(
                    status_code=400,
                    detail={
                        "message": "Lỗi: Công việc đã hoàn thành, không thể cập nhật!",
                        "error": "ERR-TASK-04: Completed task cannot be updated."
                    }
                )

            task["status"] = status_in.status

            return response(
                200,
                "Cập nhật tiến độ công việc thành công!",
                task,
                None,
                request.url.path
            )

    raise HTTPException(
        status_code=404,
        detail={
            "message": "Lỗi: Không tìm thấy công việc!",
            "error": "ERR-TASK-03: Task not found."
        }
    )


@app.get("/tasks/analytics/dashboard")
def get_dashboard_analytics(request: Request):
    total_tasks, completed_tasks, completion_rate = calculate_team_metrics()

    return response(
        200,
        "Lấy số liệu thống kê hiệu suất nhóm thành công!",
        {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_rate_percentage": completion_rate
        },
        None,
        request.url.path
    )