from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from database import books_collection
from schemas import BookCreate, BookResponse, PyObjectId
from bson import ObjectId
from typing import List

app = FastAPI(title="Book Management API", version="1.0.0")

# CORS настройки
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Создание книги
@app.post("/books/", response_model=BookResponse, tags=["Books"])
async def create_book(book: BookCreate):
    book_data = book.dict()
    result = await books_collection.insert_one(book_data)
    created_book = await books_collection.find_one({"_id": result.inserted_id})
    return created_book

# Получение всех книг (с фильтрами)
@app.get("/books/", response_model=List[BookResponse], tags=["Books"])
async def get_books(
    author: Optional[str] = None,
    genre: Optional[str] = None,
    min_rating: float = 0,
    max_rating: float = 5,
    limit: int = 10,
    skip: int = 0
):
    query = {}
    if author: query["author"] = {"$regex": author, "$options": "i"}
    if genre: query["genres"] = {"$in": [genre]}
    query["rating"] = {"$gte": min_rating, "$lte": max_rating}
    
    books = await books_collection.find(query).skip(skip).limit(limit).to_list(limit)
    return books

# Получение книги по ID
@app.get("/books/{book_id}", response_model=BookResponse, tags=["Books"])
async def get_book(book_id: str):
    if not ObjectId.is_valid(book_id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    
    book = await books_collection.find_one({"_id": ObjectId(book_id)})
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

# Обновление книги
@app.put("/books/{book_id}", response_model=BookResponse, tags=["Books"])
async def update_book(book_id: str, book: BookCreate):
    if not ObjectId.is_valid(book_id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    
    update_data = book.dict()
    update_data["updated_at"] = datetime.now()
    
    result = await books_collection.update_one(
        {"_id": ObjectId(book_id)},
        {"$set": update_data}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Book not found")
    
    updated_book = await books_collection.find_one({"_id": ObjectId(book_id)})
    return updated_book

# Удаление книги
@app.delete("/books/{book_id}", tags=["Books"])
async def delete_book(book_id: str):
    if not ObjectId.is_valid(book_id):
        raise HTTPException(status_code=400, detail="Invalid ID format")
    
    result = await books_collection.delete_one({"_id": ObjectId(book_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"message": "Book deleted"}

# Поиск по названию
@app.get("/books/search/{title}", response_model=List[BookResponse], tags=["Search"])
async def search_books(title: str):
    books = await books_collection.find(
        {"title": {"$regex": title, "$options": "i"}}
    ).to_list(100)
    return books

# Генерация OpenAPI документации
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)