from sentence_transformers import SentenceTransformer

# تحميل الموديل مرة واحدة عند استدعاء الملف
print("Loading multilingual-e5-small...")
model = SentenceTransformer('intfloat/multilingual-e5-small')

def get_embeddings(texts_list, batch_size=1000):
    """بياخد مصفوفة نصوص ويرجع مصفوفة فيكتورز"""
    # توليد الفيكتورز للمجموعة كلها مرة واحدة
    vectors = model.encode(texts_list, batch_size=batch_size, show_progress_bar= True).tolist()
    return vectors