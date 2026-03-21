#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""上传 frontend-new 到服务器"""

import paramiko
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

HOST = '42.193.116.137'
USER = 'ubuntu'
PASSWORD = '22524368041HHbbjj!!'
REMOTE_PATH = '/var/www/rag/frontend-new'
LOCAL_PATH = os.path.dirname(os.path.abspath(__file__))

# 要上传的文件和目录（排除 node_modules, .next, out）
IGNORE_DIRS = {'node_modules', '.next', 'out', '.git', '__pycache__'}
IGNORE_FILES = {'.DS_Store', 'upload_to_server.py'}

def should_ignore(name, is_dir):
    if is_dir:
        return name in IGNORE_DIRS
    return name in IGNORE_FILES

def upload_directory(sftp, local_dir, remote_dir):
    """递归上传目录"""
    try:
        sftp.stat(remote_dir)
    except FileNotFoundError:
        sftp.mkdir(remote_dir)

    for item in os.listdir(local_dir):
        local_path = os.path.join(local_dir, item)
        remote_item_path = os.path.join(remote_dir, item).replace('\\', '/')

        if os.path.isdir(local_path):
            if should_ignore(item, True):
                print(f"跳过目录: {item}")
                continue
            print(f"上传目录: {item}")
            upload_directory(sftp, local_path, remote_item_path)
        else:
            if should_ignore(item, False):
                continue
            print(f"上传文件: {item}")
            sftp.put(local_path, remote_item_path)

def main():
    print(f"连接服务器 {HOST}...")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(HOST, username=USER, password=PASSWORD, timeout=30)

    sftp = ssh.open_sftp()

    # 创建远程目录
    try:
        sftp.mkdir(REMOTE_PATH)
        print(f"创建远程目录: {REMOTE_PATH}")
    except:
        print(f"远程目录已存在: {REMOTE_PATH}")

    print(f"开始上传 {LOCAL_PATH} -> {REMOTE_PATH}")
    upload_directory(sftp, LOCAL_PATH, REMOTE_PATH)

    sftp.close()
    ssh.close()
    print("上传完成!")

if __name__ == "__main__":
    main()
