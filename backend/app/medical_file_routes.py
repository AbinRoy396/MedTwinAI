"""Opt-in router construction for isolated medical attachment integration."""
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from . import workspace
from .document_lifecycle import DocumentServiceError
from .document_routes import DocumentRoute, UploadTooLarge, media_type
from .medical_file_service import DEFAULT_REQUEST_BYTES, Category, Conflict, MedicalFileOutput, MedicalFileService, UploadItem


class FlagInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Conflict


class AttachmentMultipartParser(MultiPartParser):
    max_file_size = spool_max_size = DEFAULT_REQUEST_BYTES


async def bounded_stream(request, limit):
    received = 0
    async for chunk in request.stream():
        received += len(chunk)
        if received > limit:
            raise UploadTooLarge("payload_too_large")
        yield chunk


async def parse_upload(request, service, batch):
    if media_type(request) != "multipart/form-data":
        raise DocumentServiceError("unsupported_media_type")
    parser = AttachmentMultipartParser(request.headers, bounded_stream(request, service.max_request_size),
                                       max_files=service.max_files if batch else 1, max_fields=1)
    try:
        form = await parser.parse()
    except UploadTooLarge:
        raise DocumentServiceError("payload_too_large") from None
    except MultiPartException as error:
        code = "payload_too_large" if error.message.startswith("Too many files") else "invalid_input"
        raise DocumentServiceError(code) from None
    try:
        field = "files" if batch else "file"
        files = form.getlist(field)
        if set(form) != {field, "category"} or not files or len(form.getlist("category")) != 1:
            raise DocumentServiceError("invalid_input")
        category = TypeAdapter(Category).validate_python(form["category"])
        attachments = []
        for file in files:
            if not isinstance(file, UploadFile):
                raise DocumentServiceError("invalid_input")
            content = await file.read(service.max_file_size + 1)
            if len(content) > service.max_file_size:
                raise DocumentServiceError("payload_too_large")
            attachments.append((file.filename or "", file.content_type or "", content))
        return category, attachments
    except ValidationError:
        raise DocumentServiceError("invalid_input") from None
    finally:
        await form.close()


def build_medical_file_router(service: MedicalFileService) -> APIRouter:
    router = APIRouter(prefix=workspace.MEDICAL_FILE_PREFIX, dependencies=[Depends(workspace.authorize)],
                       route_class=DocumentRoute, tags=["medical files"])

    async def save(request, patient_id, batch):
        category, attachments = await parse_upload(request, service, batch)
        items = await run_in_threadpool(service.upload, request.cookies.get(workspace.COOKIE),
                                        patient_id, category, attachments)
        request.state.audit_in_mutation = True
        return JSONResponse([item.model_dump(mode="json") for item in items] if batch
                            else items[0].model_dump(mode="json"),
                            status_code=200 if all(item.duplicate for item in items) else 201)

    @router.post("", response_model=UploadItem, status_code=201, responses={200: {"model": UploadItem}})
    async def upload(request: Request, patient_id: str):
        return await save(request, patient_id, False)

    @router.post("/batch", response_model=list[UploadItem], status_code=201,
                 responses={200: {"model": list[UploadItem]}})
    async def upload_batch(request: Request, patient_id: str):
        return await save(request, patient_id, True)

    @router.get("", response_model=list[MedicalFileOutput])
    def listing(request: Request, patient_id: str, limit: Annotated[int, Query(ge=1, le=100)] = 50):
        return service.list(request.cookies.get(workspace.COOKIE), patient_id, limit)

    @router.get("/{file_id}", response_model=MedicalFileOutput)
    def detail(request: Request, patient_id: str, file_id: UUID):
        return service.detail(request.cookies.get(workspace.COOKIE), patient_id, file_id)

    @router.get("/{file_id}/status", response_model=MedicalFileOutput)
    def status(request: Request, patient_id: str, file_id: UUID):
        return service.detail(request.cookies.get(workspace.COOKIE), patient_id, file_id)

    @router.get("/{file_id}/original", response_class=Response)
    def original(request: Request, patient_id: str, file_id: UUID):
        mime, content = service.download(request.cookies.get(workspace.COOKIE), patient_id, file_id)
        request.state.audit_in_mutation = True
        extension = {"image/jpeg": "jpg", "image/png": "png", "application/dicom": "dcm"}[mime]
        return Response(content, media_type=mime, headers={
            "Content-Disposition": f'attachment; filename="medical-file.{extension}"',
            "Content-Security-Policy": "sandbox",
        })

    @router.post("/{file_id}/flags", response_model=MedicalFileOutput)
    async def flag(request: Request, patient_id: str, file_id: UUID):
        if media_type(request) != "application/json":
            raise DocumentServiceError("unsupported_media_type")
        try:
            raw = bytearray()
            async for chunk in bounded_stream(request, 1024):
                raw.extend(chunk)
            payload = FlagInput.model_validate_json(raw)
        except UploadTooLarge:
            raise DocumentServiceError("payload_too_large") from None
        except ValidationError:
            raise DocumentServiceError("invalid_input") from None
        result = await run_in_threadpool(service.flag, request.cookies.get(workspace.COOKIE),
                                         patient_id, file_id, payload.code)
        request.state.audit_in_mutation = True
        return result

    return router
