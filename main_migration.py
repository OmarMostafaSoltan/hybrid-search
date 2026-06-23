import db_sql_server
import data_cleaner
import model_embedder
import db_postgres

def run_migration():
    print("🚀 بدء عملية نقل وتكويد البيانات...")
    
    # 1. سحب الداتا من الـ SQL Server
    rows = db_sql_server.get_all_pharmacies()
    print(f"📦 تم سحب {len(rows)} صف بنجاح.")
    
    BATCH_SIZE = 1000
    
    # 2. المشي على الداتا بنظام الـ Batches
    for i in range(0, len(rows), BATCH_SIZE):
        batch = rows[i:i + BATCH_SIZE]
        
        # 3. تنظيف النصوص وتجهيزها للموديل
        cleaned_texts = []
        for row in batch:
            c_name = data_cleaner.clean_text(row.name)
            c_address = data_cleaner.clean_text(row.address)
            
            context = f"passage: اسم الصيدلية هو {c_name} وتقع في عنوان {c_address}"
            cleaned_texts.append(context)
            
        # 4. توليد الفيكتورز من الـ Transformer
        vectors = model_embedder.get_embeddings(cleaned_texts, batch_size=BATCH_SIZE)
        
        # 5. تجميع البيانات النهائية للإدخال
        data_to_insert = []
        for j, row in enumerate(batch):
            data_to_insert.append((row.id, row.name, row.address, vectors[j]))
            
        # 6. التخزين في الـ PostgreSQL
        db_postgres.insert_pharmacies_batch(data_to_insert)
        print(f"✅ تمت معالجة وتخزين حتى الصف: {i + len(batch)}")
        
    print("\n🎉 مبروك! عملية الـ Migration انتهت بنجاح كامل وبأعلى كفاءة نظيفة.")

if __name__ == "__main__":
    run_migration()