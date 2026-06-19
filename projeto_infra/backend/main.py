from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
import os
import time

# URL de conexão compatível com MySQL 8 utilizando o driver PyMySQL
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://infra_user:user_password@mysql:3306/infra_db?charset=utf8mb4")

# Loop para aguardar o MySQL iniciar completamente antes do backend abrir conexão
engine = None
for i in range(10):
    try:
        engine = create_engine(DATABASE_URL, pool_pre_ping=True)
        with engine.connect() as conn:
            break
    except Exception as e:
        print(f"Aguardando MySQL... Tentativa {i+1}/10.")
        time.sleep(4)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Definição do Modelo do Banco de Dados
class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100))
    email = Column(String(100))

# Cria as tabelas automaticamente se não existirem
if engine:
    Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class UserSchema(BaseModel):
    nome: str
    email: str

@app.post("/users", status_code=201)
def create_user(user: UserSchema):
    db = SessionLocal()
    try:
        db_user = UserDB(nome=user.nome, email=user.email)
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return {"message": "Usuário criado com sucesso", "id": db_user.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.get("/users")
def get_users():
    db = SessionLocal()
    try:
        users = db.query(UserDB).all()
        return users
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()