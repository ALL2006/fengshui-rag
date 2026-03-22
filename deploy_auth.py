"""
上传认证系统改造文件到服务器
"""
import paramiko
import os

# 服务器配置
HOST = "42.193.116.137"
USER = "ubuntu"
PASSWORD = "22524368041HHbbjj!!"
REMOTE_BASE = "/var/www/rag/backend"

# 本地基础路径
LOCAL_BASE = r"E:\工作区\rag_system\rag_system_pro\backend"

# 需要上传的文件列表
FILES_TO_UPLOAD = [
    # 新建文件
    ("app/core/database.py", "app/core/database.py"),
    ("app/models/db_user.py", "app/models/db_user.py"),
    ("app/repositories/__init__.py", "app/repositories/__init__.py"),
    ("app/repositories/user_repository.py", "app/repositories/user_repository.py"),
    # 修改的文件
    ("app/middleware/auth_middleware.py", "app/middleware/auth_middleware.py"),
    ("app/api/endpoints/auth.py", "app/api/endpoints/auth.py"),
    ("app/main.py", "app/main.py"),
    ("app/core/config.py", "app/core/config.py"),
    ("app/models/user.py", "app/models/user.py"),
    ("requirements.txt", "requirements.txt"),
]

def upload_files():
    """上传文件到服务器"""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        print(f"Connecting to {HOST}...")
        ssh.connect(HOST, username=USER, password=PASSWORD)
        sftp = ssh.open_sftp()

        success_count = 0
        for local_rel, remote_rel in FILES_TO_UPLOAD:
            local_path = os.path.join(LOCAL_BASE, local_rel)
            remote_path = f"{REMOTE_BASE}/{remote_rel}"

            if not os.path.exists(local_path):
                print(f"  [SKIP] Local file not found: {local_rel}")
                continue

            try:
                sftp.put(local_path, remote_path)
                print(f"  [OK] Uploaded: {remote_rel}")
                success_count += 1
            except Exception as e:
                print(f"  [FAIL] Upload failed: {remote_rel} - {e}")

        sftp.close()
        print(f"\nUpload complete: {success_count}/{len(FILES_TO_UPLOAD)} files")
        return True

    except Exception as e:
        print(f"Connection failed: {e}")
        return False
    finally:
        ssh.close()

if __name__ == "__main__":
    upload_files()
