from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///qlsv.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# Secret key bắt buộc để sử dụng chức năng flash thông báo
app.config["SECRET_KEY"] = "qlsv-secret-key-123"

db = SQLAlchemy(model_class=Base)
db.init_app(app)

class Student(db.Model):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    mssv: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    gpa: Mapped[float] = mapped_column(default=0.0)

    def __repr__(self):
        return f"<Student(id={self.id}, mssv='{self.mssv}', name='{self.name}', gpa={self.gpa})>"

with app.app_context():
    db.create_all()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        mssv = request.form.get("mssv", "").strip()
        name = request.form.get("name", "").strip()
        
        try:
            gpa = float(request.form.get("gpa", 0.0))
        except ValueError:
            gpa = 0.0

        if not mssv or not name:
            flash("Vui lòng điền đầy đủ MSSV và Họ tên!", "danger")
            return redirect(url_for("index"))

        # Kiểm tra trùng MSSV
        existing = db.session.scalar(db.select(Student).where(Student.mssv == mssv))
        if existing:
            flash(f"MSSV '{mssv}' đã tồn tại trong hệ thống!", "danger")
        else:
            new_sv = Student(mssv=mssv, name=name, gpa=gpa)
            db.session.add(new_sv)
            db.session.commit()
            flash(f"Thêm sinh viên '{name}' thành công!", "success")

        return redirect(url_for("index"))

    # Xử lý GET: Lấy tham số page từ URL (mặc định trang 1, 5 sinh viên/trang)
    page = request.args.get("page", 1, type=int)
    query = db.select(Student).order_by(Student.id.desc())
    pagination = db.paginate(query, page=page, per_page=5, error_out=False)

    return render_template("students.html", pagination=pagination)

@app.get("/them-mau")
def add_simple():
    total = db.session.scalar(db.select(func.count(Student.id)))
    
    if total > 0:
        return "Đã có dữ liệu trong bảng Student. Không thể thêm mẫu."

    an = Student(mssv="23T1020002", name="Nguyễn Văn An", gpa=8.5)
    before = an.id
    
    db.session.add(an)
    db.session.add_all([
        Student(mssv="23T1020003", name="Trần Thị Bình", gpa=6.8),
        Student(mssv="23T1020004", name="Lê Hoàng Cường", gpa=9.1),
        Student(mssv="23T1020005", name="Phạm Thị Dung", gpa=7.5),
        Student(mssv="23T1020006", name="Vũ Minh Đức", gpa=8.0),
    ])
    
    db.session.commit()

    return (
        f"Đã thêm 5 sinh viên. ID của A: "
        f"trước commit = {before}, "
        f"sau commit = {an.id}"
    )

@app.get("/thu-truy-van")
def try_queries():
    if db.session.scalar(db.select(func.count(Student.id))) == 0:
        return "Chưa có dữ liệu trong bảng Student. Vui lòng truy cập /them-mau trước."
    
    line = []
    line.append(f"1. get(3): {db.session.get(Student, 3)}")
    line.append(f"2. get(99): {db.session.get(Student, 99)}")
    
    everyone = db.session.execute(db.select(Student)).scalars().all()
    line.append(f"3. Tất cả : {len(everyone)} sinh viên")
    
    stmt = (db.select(Student)
            .where(Student.gpa > 8.0)
            .order_by(Student.gpa.desc()))
    good = db.session.execute(stmt).scalars().all()
    line.append(f"4. Điểm > 8.0: {good}")
    
    binh = db.session.scalar(db.select(Student).filter_by(mssv="23T1020003"))
    line.append(f"5. filter_by(mssv='23T1020003'): {binh}")
    
    count = db.session.scalar(db.select(func.count(Student.id)).filter_by(mssv="23T1020003"))
    line.append(f"6. count(mssv='23T1020003'): {count}")
    
    return "\n".join(line), 200, {"Content-Type": "text/plain; charset=utf-8"}

if __name__ == "__main__":
    app.run(debug=True)