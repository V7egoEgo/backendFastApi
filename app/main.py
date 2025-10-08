from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
import os
import json
from urllib import request as urlrequest
from urllib import parse as urlparse
import re
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


app = FastAPI(
    title="Backend API",
    description="API для отправки форм в Telegram",
    version="1.0.0"
)

# CORS settings
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Обработчик ошибок валидации"""
    errors = []
    for error in exc.errors():
        field = error["loc"][-1] if error["loc"] else "unknown"
        message = error["msg"]
        errors.append(f"{field}: {message}")
    
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "message": "Ошибка валидации данных",
            "details": errors
        }
    )


@app.get("/")
def root():
    return {
        "message": "Backend API is running",
        "endpoints": ["/ping", "/tgMessage", "/quickContact", "/files", "/docs", "/redoc"],
    }

@app.get("/files")
def list_files():
    """Получить список доступных файлов"""
    import os
    files_dir = "files"
    
    if not os.path.exists(files_dir):
        return {"files": [], "message": "Папка files не найдена"}
    
    files = []
    for filename in os.listdir(files_dir):
        file_path = os.path.join(files_dir, filename)
        if os.path.isfile(file_path):
            file_size = os.path.getsize(file_path)
            files.append({
                "name": filename,
                "size": file_size,
                "size_human": f"{file_size} bytes"
            })
    
    return {
        "files": files,
        "total": len(files),
        "message": f"Найдено {len(files)} файлов"
    }

@app.get("/files/{filename}")
def get_file(filename: str):
    """Получить конкретный файл по имени"""
    import os
    file_path = os.path.join("files", filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Файл {filename} не найден")
    
    if not os.path.isfile(file_path):
        raise HTTPException(status_code=400, detail=f"{filename} не является файлом")
    
    # Определяем MIME тип по расширению
    mime_types = {
        ".txt": "text/plain",
        ".json": "application/json",
        ".pdf": "application/pdf",
        ".doc": "application/msword",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    }
    
    file_ext = os.path.splitext(filename)[1].lower()
    content_type = mime_types.get(file_ext, "application/octet-stream")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type=content_type
    )


@app.get("/ping")
def ping():
    return {"message": "pong"}


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/excel")
def get_excel():
    """
    Генерирует Excel файл с данными заявок
    """
    try:
        # Создаем тестовые данные (в реальном проекте здесь будет запрос к БД)
        data = [
            {
                "Имя": "Иван",
                "Телефон": "+7900123456",
                "Email": "ivan@test.com",
                "Категория": "сантехника",
                "Комментарий": "Хочу заказать сантехнику",
                "Согласие": "Да",
                "Дата": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            },
            {
                "Имя": "Мария",
                "Телефон": "+7900987654",
                "Email": "maria@test.com",
                "Категория": "аксессуары",
                "Комментарий": "Нужны аксессуары",
                "Согласие": "Да",
                "Дата": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
        ]
        
        # Создаем DataFrame
        df = pd.DataFrame(data)
        
        # Создаем временный файл
        with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
            # Сохраняем в Excel
            df.to_excel(tmp_file.name, index=False, engine='openpyxl')
            tmp_file_path = tmp_file.name
        
        # Возвращаем файл
        filename = f"заявки_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        return FileResponse(
            path=tmp_file_path,
            filename=filename,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании Excel: {str(e)}")


def validate_phone(value: str) -> str:
    """Универсальная валидация телефона"""
    if not value:
        raise ValueError("Телефон не может быть пустым")
    
    # Убираем все символы кроме цифр
    digits_only = re.sub(r'\D', '', value)
    
    # Проверяем формат: начинается с 7 и содержит 11 цифр
    if not re.fullmatch(r"^7\d{10}$", digits_only):
        raise ValueError("Телефон должен начинаться с 7 и содержать ровно 11 цифр")
    
    return digits_only

def validate_category_id(value) -> int:
    """Универсальная валидация ID категории"""
    if value is None:
        return 4  # По умолчанию
    
    # Принимаем строки и числа, конвертируем в int
    if isinstance(value, str):
        try:
            value = int(value)
        except ValueError:
            raise ValueError("ID категории должен быть числом")
    
    # Проверяем диапазон
    if value not in [1, 2, 3, 4]:
        raise ValueError("ID категории должен быть 1, 2, 3 или 4")
    
    return value

class SubmitRequest(BaseModel):
    name: str = Field(description="Имя")
    phone: str = Field(description="Телефон: 11 цифр, начинается с 7", examples=["79099092312"])
    email: str | None = Field(default="", description="Email (необязательно)")
    category_id: int | None = Field(default=4, description="ID категории (1-4, по умолчанию 4)")
    comment: str | None = Field(default="", description="Комментарий (необязательно)")
    agreement: bool = Field(description="Согласие на обработку данных")
    
    @field_validator("phone")
    @classmethod
    def validate_phone_field(cls, value: str) -> str:
        return validate_phone(value)
    
    @field_validator("category_id")
    @classmethod
    def validate_category_id_field(cls, value) -> int:
        return validate_category_id(value)

class QuickContactRequest(BaseModel):
    name: str = Field(description="Имя")
    phone: str = Field(description="Телефон: 11 цифр, начинается с 7", examples=["79099092312"])
    comment: str | None = Field(default="", description="Комментарий (необязательно)")
    agreement: bool = Field(description="Согласие на обработку данных")
    
    @field_validator("phone")
    @classmethod
    def validate_phone_field(cls, value: str) -> str:
        return validate_phone(value)


def _send_to_telegram(name: str, phone: str, email: str, category_id: int, comment: str, agreement: bool, bot_token: str, chat_id: str) -> dict:
    # Маппинг категорий
    category_names = {
        1: "сантехника",
        2: "аксессуары", 
        3: "инженерное оборудование",
        4: "другие товары"
    }
    
    category_name = category_names.get(category_id, f"категория {category_id}")
    
    text_lines = [
        f"🛒 НОВЫЙ ЗАКАЗ",
        f"",
        f"👤 {name} хотел бы заказать у вас",
        f"",
        f"📋 Категория: {category_name}",
        f"",
        f"📞 Контактные данные:",
        f"   📱 Телефон: +{phone}",
        f"   📧 Email: {email if email else 'не указан'}",
        f"",
        f"💬 Комментарий: {comment if comment else 'не указан'}"
    ]
    text = "\n".join(text_lines)

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload_dict = {"chat_id": chat_id, "text": text}
    data_bytes = urlparse.urlencode(payload_dict).encode("utf-8")

    req = urlrequest.Request(api_url, data=data_bytes, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urlrequest.urlopen(req, timeout=10) as resp:
        body = resp.read().decode("utf-8")
        parsed = json.loads(body)
        return parsed


def _send_quick_contact_to_telegram(name: str, phone: str, comment: str, agreement: bool, bot_token: str, chat_id: str) -> dict:
    """Отправка быстрой связи в Telegram"""
    
    text_lines = [
        f"🚨 БЫСТРАЯ СВЯЗЬ",
        f"",
        f"👤 {name} хочет связаться с вами",
        f"",
        f"📞 Контактные данные:",
        f"   Телефон: +{phone}",
        f"",
        f"💬 Комментарий: {comment}" if comment else "💬 Комментарий: не указан"
    ]
    text = "\n".join(text_lines)

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload_dict = {"chat_id": chat_id, "text": text}
    data_bytes = urlparse.urlencode(payload_dict).encode("utf-8")

    req = urlrequest.Request(api_url, data=data_bytes, method="POST")
    req.add_header("Content-Type", "application/x-www-form-urlencoded")
    with urlrequest.urlopen(req, timeout=10) as resp:
        body = resp.read().decode("utf-8")
        parsed = json.loads(body)
        return parsed


@app.post("/tgMessage")
def submit(payload: SubmitRequest):
    # Дополнительная валидация
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Имя не может быть пустым")
    
    if not payload.phone.strip():
        raise HTTPException(status_code=400, detail="Телефон не может быть пустым")
    

    
    if not payload.agreement:
        raise HTTPException(status_code=400, detail="Необходимо согласие на обработку данных")
    
    # Email может быть пустым
    if not payload.email:
        payload.email = ""
    
    # Комментарий может быть пустым
    if not payload.comment:
        payload.comment = ""
    
    # Автоматически устанавливаем категорию 4, если не выбрана
    if not payload.category_id or payload.category_id not in [1, 2, 3]:
        payload.category_id = 4
    
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    # Debug logging
    print(f"DEBUG: bot_token = {bot_token}")
    print(f"DEBUG: chat_id = {chat_id}")
    print(f"DEBUG: payload = {payload.model_dump()}")

    telegram_result: dict | None = None
    telegram_sent: bool = False
    telegram_error: str | None = None

    if bot_token and chat_id:
        try:
            print(f"DEBUG: Attempting to send to Telegram...")
            telegram_result = _send_to_telegram(
                payload.name,
                payload.phone,
                payload.email,
                payload.category_id,
                payload.comment,
                payload.agreement,
                bot_token,
                chat_id,
            )
            print(f"DEBUG: Telegram response = {telegram_result}")
            telegram_sent = bool(telegram_result.get("ok"))
            if not telegram_sent:
                telegram_error = json.dumps(telegram_result, ensure_ascii=False)
        except Exception as exc:
            print(f"DEBUG: Exception occurred: {exc}")
            telegram_error = str(exc)
    else:
        telegram_error = "Отсутствует токен бота или ID чата (установите переменные окружения TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID)"
        print(f"DEBUG: Missing credentials - bot_token: {bool(bot_token)}, chat_id: {bool(chat_id)}")

    return {
        "status": "ok",
        "received": {
            "name": payload.name,
            "phone": payload.phone,
            "email": payload.email,
            "category_id": payload.category_id,
            "comment": payload.comment,
            "agreement": payload.agreement,
        },
        "telegram_sent": telegram_sent,
        "telegram_error": telegram_error,
        "telegram_response": telegram_result,
    }

@app.post("/quickContact")
def quick_contact(payload: QuickContactRequest):
    """
    Быстрая связь - упрощенная форма
    """
    # Дополнительная валидация
    if not payload.name.strip():
        raise HTTPException(status_code=400, detail="Имя не может быть пустым")
    
    if not payload.phone.strip():
        raise HTTPException(status_code=400, detail="Телефон не может быть пустым")
    
    if not payload.agreement:
        raise HTTPException(status_code=400, detail="Необходимо согласие на обработку данных")
    
    # Комментарий может быть пустым
    if not payload.comment:
        payload.comment = ""
    
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    # Debug logging
    print(f"DEBUG: [QuickContact] bot_token = {bot_token}")
    print(f"DEBUG: [QuickContact] chat_id = {chat_id}")
    print(f"DEBUG: [QuickContact] payload = {payload.model_dump()}")

    telegram_result: dict | None = None
    telegram_sent: bool = False
    telegram_error: str | None = None

    if bot_token and chat_id:
        try:
            print(f"DEBUG: [QuickContact] Attempting to send to Telegram...")
            telegram_result = _send_quick_contact_to_telegram(
                payload.name,
                payload.phone,
                payload.comment,
                payload.agreement,
                bot_token,
                chat_id,
            )
            print(f"DEBUG: [QuickContact] Telegram response = {telegram_result}")
            telegram_sent = bool(telegram_result.get("ok"))
            if not telegram_sent:
                telegram_error = json.dumps(telegram_result, ensure_ascii=False)
        except Exception as exc:
            print(f"DEBUG: [QuickContact] Exception occurred: {exc}")
            telegram_error = str(exc)
    else:
        telegram_error = "Отсутствует токен бота или ID чата (установите переменные окружения TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID)"
        print(f"DEBUG: [QuickContact] Missing credentials - bot_token: {bool(bot_token)}, chat_id: {bool(chat_id)}")

    return {
        "status": "ok",
        "received": {
            "name": payload.name,
            "phone": payload.phone,
            "comment": payload.comment,
            "agreement": payload.agreement,
        },
        "telegram_sent": telegram_sent,
        "telegram_error": telegram_error,
        "telegram_response": telegram_result,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
