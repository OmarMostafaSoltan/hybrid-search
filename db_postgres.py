import psycopg2
from psycopg2.extras import execute_values
import os
from dotenv import load_dotenv

def get_pg_connection():
    return psycopg2.connect(
        dbname=os.getenv("PG_DBNAME"), 
        user=os.getenv("PG_USER"), 
        password=os.getenv("PG_PASSWORD"), 
        host=os.getenv("PG_HOST"), 
        port=os.getenv("PG_PORT")
    )

def insert_pharmacies_batch(data_batch):
    """بياخد دفعة بيانات جاهزة، وبيأكد إن العمود والكشافات موجودين، وبعدين يخزن ويحدث"""
    conn = get_pg_connection()
    cursor = conn.cursor()
    
    # 1. الحركة الصايعة: بنقول للبوستجري أعملي العمود والكشاف لو مش موجودين
    # عشان نضمن إن الكود مش هيضرب أبداً حتى لو الجدول لسه جديد
    cursor.execute("ALTER TABLE pharmacies ADD COLUMN IF NOT EXISTS text_search_vector tsvector;")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_pharmacies_text_gin ON pharmacies USING gin(text_search_vector);")
    
    # 2. كويري الإدخال الأساسي للـ Batch (الـ 4 عناصر بتوعك)
    insert_query = """
        INSERT INTO pharmacies (id, name, address, embedding) 
        VALUES %s
        ON CONFLICT (id) DO NOTHING;
    """
    execute_values(cursor, insert_query, data_batch)
    
    # 3. تحديث عمود الـ tsvector للـ 1000 صف اللي لسه نازلين حالا
    update_query = """
        UPDATE pharmacies 
        SET text_search_vector = to_tsvector('arabic', COALESCE(name, '') || ' ' || COALESCE(address, ''))
        WHERE text_search_vector IS NULL;
    """
    cursor.execute(update_query)
    
    conn.commit()
    cursor.close()
    conn.close()



def search_pharmacies_hybrid(search_vector, formatted_text_query, limit=5):
    """البحث الهجين: يدمج بين ترتيب الفيكتور الذكي (HNSW) وترتيب الكلمات الحرفي (tsvector)"""
    conn = get_pg_connection()
    cursor = conn.cursor()
    
    # الكويري الجديد بيعمل مسارين بالتوازي (متجهي ونصي) وبيدمج بـ RRF على أعلى 50 عنصر
    query = """
        WITH 
        -- 1. مسار البحث المتجهي (فهرس الأرقام)
        vector_search AS (
          SELECT id, 
                 ROW_NUMBER() OVER (ORDER BY embedding <=> %s::vector) as rank
          FROM pharmacies
          ORDER BY embedding <=> %s::vector
          LIMIT 50
        ),
        
        -- 2. مسار البحث النصي (فهرس الكلمات المتقطعة tsvector)
        text_search AS (
          SELECT id, 
                 ROW_NUMBER() OVER (ORDER BY ts_rank_cd(text_search_vector, to_tsquery('arabic', %s)) DESC) as rank
          FROM pharmacies
          WHERE text_search_vector @@ to_tsquery('arabic', %s)
          ORDER BY ts_rank_cd(text_search_vector, to_tsquery('arabic', %s)) DESC
          LIMIT 50
        )
        
        -- 3. الدمج وحساب الترتيب النهائي المشترك
        SELECT 
            p.id, p.name, p.address,
            (COALESCE(1.0 / (60.0 + v.rank), 0.0) + COALESCE(1.0 / (60.0 + t.rank), 0.0)) * 100 AS hybrid_score
        FROM vector_search v
        FULL OUTER JOIN text_search t ON v.id = t.id
        JOIN pharmacies p ON p.id = COALESCE(v.id, t.id)
        ORDER BY hybrid_score DESC
        LIMIT %s;
    """
    
    # بنبصي المتغيرات بالترتيب اللي محتاجه الـ SQL فوق
    cursor.execute(query, (
        search_vector, search_vector,          # للمسار المتجهي
        formatted_text_query, formatted_text_query, formatted_text_query, # للمسار النصي
        limit                                  # للـ Limit النهائي
    ))
    results = cursor.fetchall()
    
    cursor.close()
    conn.close()
    return results

# def search_pharmacies_by_vector(search_vector, limit=5):
#     """بتاخد فيكتور البحث وتروح تدور بيه جوه البوستجرس وتجيب أقرب نتائج"""
#     conn = get_pg_connection()
#     cursor = conn.cursor()
    
#     # الكويري السحري اللي بيحسب نسبة التشابه ويرتب من الأقرب للأبعد
#     query = """
#         SELECT id, name, address, 
#                (1 - (embedding <=> %s::vector)) * 100 as similarity_percentage
#         FROM pharmacies 
#         ORDER BY embedding <=> %s::vector 
#         LIMIT %s;
#     """
    
#     # بنبصي الفيكتور مرتين (مرة للحساب ومرة للترتيب) والـ Limit
#     cursor.execute(query, (search_vector, search_vector, limit))
#     results = cursor.fetchall()
    
#     cursor.close()
#     conn.close()
#     return results