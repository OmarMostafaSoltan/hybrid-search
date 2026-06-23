import data_cleaner
import model_embedder
import db_postgres

# 1. استيراد كلاس الـ CrossEncoder
from sentence_transformers import CrossEncoder

# 2. تحميل موديل الـ Reranker الخفيف في الرام (بيتحمل مرة واحدة بس عند تشغيل السيرفر)
print("📥 Loading BGE Reranker model into RAM...")
reranker_model = CrossEncoder("mixedbread-ai/mxbai-rerank-xsmall-v1")
print("✨ Reranker model is ready!")


def do_hybrid_search(user_name, user_address):
    print(f"\n🔍 مستلم بحث هجين عن -> الاسم: ({user_name}) | العنوان: ({user_address})")
    
    # 1. تنظيف المدخلات بنفس المسطرة
    c_name = data_cleaner.clean_text(user_name)
    c_address = data_cleaner.clean_text(user_address)
    
    # 2. صياغة "السياق الموحد" للفيكتور (مع بادئة query: الخاصة بـ E5)
    search_context = f"query: ابحث عن صيدلية مطابقة لـ {c_name} في عنوان {c_address}"
    
    # 3. تحويل السياق ده لفيكتور (384 رقم)
    search_vector = model_embedder.get_embeddings([search_context])[0]
    
    # 4. 👇 الحتة الجديدة: تجهيز النص المفرود للـ tsquery في البوستجري 👇
    # بنجمع الكلمات النظيفة ونفصل بينها بـ & (علامة AND المنطقية للبحث النصي)
    combined_clean_text = f"{c_name} {c_address}".strip()
    formatted_text_query = " & ".join([f"'{word}'" for word in combined_clean_text.split() if word])
    
    # حماية لو المستخدم ساب الخانات فاضية تماماً عشان الكويري ما يضربش
    if not formatted_text_query:
        formatted_text_query = "''"
    
    # 5. 👇 استدعاء الدالة الجديدة وتمرير الفيكتور + النص المفرود 👇
    print("🚀 جاري الاستعلام الهجين (RRF) من قاعدة البيانات...")
    db_results = db_postgres.search_pharmacies_hybrid(search_vector, formatted_text_query, limit=10)
    
    if not db_results:
        return []
    # ------------------ 🌟 مرحلة الـ Reranking السحرية الجديدة 🌟 ------------------
    print("🧠 جاري إعادة الترتيب الذكي بواسطة الـ AI المتخصص (Cross-Encoder)...")
    
    # صياغة سؤال المستخدم الأصلي اللطيف اللي الموديل هيقارن بيه
    raw_user_query = f"اسم الصيدلية: {user_name}، العنوان: {user_address}"
    
    # تجهيز البيانات على شكل أزواج (Pairs): [سؤال المستخدم, النص الكامل للصيدلية المرشحة]
    pairs = []
    for row in db_results:
        # row[1] هو الاسم و row[2] هو العنوان القادمين من قاعدة البيانات
        pharmacy_text = f"اسم الصيدلية: {row[1]}، العنوان: {row[2]}"
        pairs.append([raw_user_query, pharmacy_text])
        
    # الموديل بيقرأ الـ Pairs كلها مع بعض بتركيز ويطلع سكور دقيق جداً لكل صيدلية
    rerank_scores = reranker_model.predict(pairs)
    
    # تجميع البيانات القديمة مع الاسكورات الجديدة بتاعة الـ Reranker
    final_output = []
    for index, row in enumerate(db_results):
        final_output.append({
            "id": row[0],
            "name": row[1],
            "address": row[2],
            "old_hybrid_score": row[3],
            "rerank_score": float(rerank_scores[index]) # السكور الجديد الخارق
        })
        
    # إعادة ترتيب القائمة بالكامل بناءً على الـ rerank_score من الأعلى للأقل
    final_output = sorted(final_output, key=lambda x: x["rerank_score"], reverse=True)
    # ----------------------------------------------------------------------
    
    # 6. عرض النتائج النهائية بعد الترتيب الخارق
    print("\n🎯 الترتيب النهائي الفائق بعد الـ Reranker:")
    print("=" * 60)
    for index, item in enumerate(final_output):
        print(f"المركز [{index + 1}] | ID: {item['id']} | سكور الـ Reranker: {item['rerank_score']:.4f}")
        print(f"الاسم: {item['name']}")
        print(f"العنوان: {item['address']}")
        print(f"(السكور القديم بتاع الـ RRF كان: {item['old_hybrid_score']:.2f})")
        print("-" * 60)
    
    # عشان نخلي الكود ده يشتغل مع الـ API عندك من غير ما نغير هناك أي حاجة،
    # هنرجع الـ داتا على شكل tuples برضه بس الترتيب الجديد، والـ score الجديد في الـ index رقم 3
    api_compatible_results = []
    for item in final_output:
        api_compatible_results.append((item["id"], item["name"], item["address"], item["rerank_score"]))

    return api_compatible_results

# === حتة تجريبية سريعة عشان تشغل الفايل ده وتشوفه بعينك ===
if __name__ == "__main__":
    # تخيل إن المستخدم كتب داتا ملغبطة وفيها أخطاء إملائية ومسافات
    test_name = "جولي"
    test_address = "محل"
    
    do_hybrid_search(test_name, test_address)