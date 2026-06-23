from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager  # 👈 أضفنا المكتبة دي
import search_service  
import model_embedder

# 1. تعريف الـ Lifespan بالطريقة الحديثة البديلة لـ startup
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 [SYSTEM] Loading model into RAM using Lifespan...")
    # تحميل وتثبيت الموديل في الرام عند بداية تشغيل السيرفر
    _ = model_embedder.get_embeddings(["init"])
    print("✨ [SYSTEM] Server is ready and model is fully cached!")
    yield  # الكود بيقف هنا والسيرفر بيفضل شغال ومستقر

# 2. باصينا الـ lifespan جوه الـ FastAPI علطول
app = FastAPI(lifespan=lifespan)

class SearchRequest(BaseModel):
    name: str
    address: str

@app.post("/api/pharmacies/search")
def search_pharmacies(request: SearchRequest):
    try:
        # تأمينالمدخلات: لو جالي الحقل None بنحوله لنص فاضي عشان الدوال ما تضربش
        req_name = request.name if request.name else ""
        req_address = request.address if request.address else ""
        
        # حماية إضافية: لو الإثنين فاضيين تماماً، بنرجع لستة فاضية فوراً بدل ما نتعب قاعدة البيانات والموديل
        if not req_name.strip() and not req_address.strip():
            return {"status": "success", "results": []}
        
        # بننادي دالتك السحرية مباشرة بسطر واحد!
        db_results = search_service.do_hybrid_search(req_name, req_address)
        
        # تحويل النتيجة لشكل JSON شيك يروح للـ .NET
        output = []
        for row in db_results:
            output.append({
                "id": row[0],
                "name": row[1],
                "address": row[2],
                "hybrid_score": round(row[3], 2)
            })
            
        return {"status": "success", "results": output}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))