import pymysql

DB_CONFIG = {
    'host': '127.0.0.1',
    'port': 3306,
    'user': 'root',
    'password': 'db123',   #自己的数据库密码
    'charset': 'utf8mb4',
    'database': 'wu_dai',     #自己的数据库名称
    'cursorclass': pymysql.cursors.DictCursor
}
#没数据库怎么办？
'''
神了，离神很近离人很远了！
https://dev.mysql.com/downloads/mysql/
下载mysql，win+R输入cmd打开控制台
/cd 进入mysql安装目录的bin文件所在的根目录 
用mysql -u root -p
CREATE DATABASE IF NOT EXISTS 数据库名 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; #创建数据库别告诉我你连复制粘贴都不会
PS：更改密码请用（ALTER USER USER() IDENTIFIED BY '你的新密码';）
旧版mysql与新版Navicat Premium 15不兼容容易出现未知错误
'''


def get_db_connection():
    return pymysql.connect(**DB_CONFIG)


def init_database():
    """初始化数据库：创建表结构及默认数据（仅第一次执行）"""
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS user
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               username
                               VARCHAR
                           (
                               50
                           ) NOT NULL UNIQUE,
                               password VARCHAR
                           (
                               100
                           ) NOT NULL,
                               tags VARCHAR
                           (
                               255
                           ) DEFAULT '无',
                               intro TEXT,
                               highlight TEXT
                               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 找到创建 comments 表的地方，替换为：
            # 2. 创建 sins 表
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS sins
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               uploader_id
                               INT
                               NOT
                               NULL,
                               content
                               TEXT
                               NOT
                               NULL,
                               create_time
                               TIMESTAMP
                               DEFAULT
                               CURRENT_TIMESTAMP
                           ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 3. 创建 media 表
            cursor.execute("""
                           CREATE TABLE IF NOT EXISTS media
                           (
                               id
                               INT
                               AUTO_INCREMENT
                               PRIMARY
                               KEY,
                               filename
                               VARCHAR
                           (
                               255
                           ) NOT NULL,
                               file_type ENUM
                           (
                               'image',
                               'video'
                           ) NOT NULL,
                               category VARCHAR
                           (
                               50
                           ) DEFAULT 'memory',
                               uploader_id INT DEFAULT NULL,
                               description TEXT DEFAULT NULL, /* 新增这一行 */
                               upload_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                               ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
                           """)

            # 4. 检查并插入默认管理员账号
            cursor.execute("SELECT id FROM user WHERE username = 'admin'")
            if not cursor.fetchone():
                cursor.execute("""
                               INSERT INTO user (username, password, tags, intro, highlight)
                               VALUES ('admin', '123456', '无', '无', '无')
                               """)
                print("✅ 初始化完成：已创建数据表并生成默认管理员 (admin/123456)")
            else:
                print("ℹ️ 数据库已存在，跳过初始化。")

        conn.commit()
    except pymysql.MySQLError as e:
        print(f"❌ 数据库初始化失败: {e}")
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
