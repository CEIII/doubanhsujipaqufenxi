import requests
from bs4 import BeautifulSoup
import time
import re
import random
import pymysql.cursors
import csv
import os
from hdfs import InsecureClient

def page_request(url, ua):
    response = requests.get(url, headers=ua)
    html = response.content.decode('utf-8')
    return html

def wait_for_safe_mode_exit(hdfs_client):
    """等待 HDFS 安全模式退出"""
    print("检测到 HDFS 处于安全模式，等待自动退出...")
    while True:
        try:
            # 尝试获取文件系统状态
            status = hdfs_client.status('/')
            print("HDFS 已退出安全模式")
            break
        except Exception as e:
            if "Name node is in safe mode" in str(e):
                print("HDFS 仍在安全模式中，等待 30 秒后重试...")
                time.sleep(30)
            else:
                print(f"检查 HDFS 状态时发生其他错误: {e}")
                break

# 子网页处理
def sub_page_request(info_list):
    ua = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0'}
    sub_html = []
    for url in info_list:
        html = page_request(url, ua)
        sub_html.append(html)
    return sub_html


def page_parse(html):
    soup = BeautifulSoup(html, 'html.parser')
    # 评分
    All_rating = soup.findAll("span", attrs={"class": "rating_nums"})
    rates_lsit = []
    for rate in All_rating:
        rates_lsit.append(rate.string)
    print("已获得评分")

    # 评论数
    star_divs = soup.find_all("div", class_="star clearfix")
    ratenum_lsit = []
    for div in star_divs:
        span_tag = div.find("span", class_="pl")
        text = span_tag.text.strip()
        parts = [part.strip() for part in text.split('\n')]  # 用回车分割
        number = parts[1]
        ratenum_lsit.append(number)
    print("已获得评论数")

    # 书名
    pl2_divs = soup.find_all("div", class_="pl2")
    bookname_list = []
    for div in pl2_divs:
        a_tag = div.find("a")
        if a_tag and "title" in a_tag.attrs:
            bookname_list.append(a_tag["title"])
    print("已获得书名")

    # 书的具体网站
    bookurl_list = []
    for div in pl2_divs:
        a_tag = div.find("a")
        if a_tag and "href" in a_tag.attrs:
            bookurl_list.append(a_tag["href"])

    # 查找所有包含书籍信息的 p 标签，找作者以及出版日期
    info_tags = soup.find_all('p', class_='pl')
    author_list = []
    publicdate_list = []
    for tag in info_tags:
        text = tag.text.strip()
        if text.count('/') >= 3:
            # 分割文本获取各部分信息
            parts = [part.strip() for part in text.split('/')]
            # 提取作者名（第一部分）
            author = parts[0]
            # 提取出版日期（倒数第二部分）
            pub_date = parts[-2] if len(parts) >= 2 else "未找到出版日期"
            author_list.append(author)
            publicdate_list.append(pub_date)
    print("已获得作者及出版日期")

    # 简介
    intro_list = []
    sub_html = sub_page_request(bookurl_list)
    for h in sub_html:
        soup1 = BeautifulSoup(h, 'html.parser')
        target_div1 = soup1.find("div", id="link-report")
        if target_div1:
            target_span = target_div1.find("span", class_="all hidden")
            if target_span:
                inner_div = target_span.find("div", class_="intro")
                if inner_div:
                    intro_text = inner_div.get_text(separator="\n", strip=True)
                    intro_list.append(intro_text)
                else:
                    intro_list.append("未找到简介")
            else:
                inner_div1 = target_div1.find("div", class_="intro")
                if inner_div1:
                    intro_text1 = inner_div1.get_text(separator="\n", strip=True)
                    intro_list.append(intro_text1)
                else:
                    intro_list.append("未找到简介")
        else:
            intro_list.append("未找到简介")
        time.sleep(random.uniform(5, 10))
    print("已获得简介")

    # 爬取图片链接
    pic_url_list = []
    a_class = soup.find_all("a", class_="nbg")
    for atag in a_class:
        img_tag = atag.find('img')
        if img_tag and "src" in img_tag.attrs:
            pic_url_list.append(img_tag["src"])
    print("已获得图片链接")

    return [bookname_list, pic_url_list, author_list, publicdate_list, intro_list, rates_lsit, ratenum_lsit]


def save_mysql(info_list):
    # 连接到 MySQL 数据库
    connection = pymysql.connect(
        host='localhost',  # 数据库主机地址
        port=3306,
        user='root',  # 数据库用户名
        passwd='Llr03578269',  # 数据库密码
        database='shujucaiji',  # 数据库名
        charset='utf8mb4',
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            # 解包 info_list
            bookname_list, pic_url_list, author_list, publicdate_list, intro_list, rates_list, ratenum_list = info_list

            # 插入数据
            for i in range(len(bookname_list)):
                bookname = bookname_list[i]
                pic_url = pic_url_list[i]
                author = author_list[i]
                publicdate = publicdate_list[i]
                intro = intro_list[i]
                rate = rates_list[i] if i < len(rates_list) else None
                ratenum = ratenum_list[i] if i < len(ratenum_list) else None

                insert_query = """
                INSERT INTO books (书名, 封面图片链接, 作者, 出版日期, 简介, 评分, 评论数)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """
                cursor.execute(insert_query, (bookname, pic_url, author, publicdate, intro, rate, ratenum))

        # 提交更改
        connection.commit()
        print("数据已成功插入数据库")
    except Exception as e:
        print(f"插入数据时出现错误: {e}")
    finally:
        # 关闭连接
        connection.close()


def save_to_csv(info_list, filename='douban_books.csv', write_header=True):
    rows_count = len(info_list[0])
    rows = []
    for i in range(rows_count):
        row = [data_list[i] for data_list in info_list]
        rows.append(row)
    try:
        with open(filename, 'a', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.writer(csvfile)
            if csvfile.tell() == 0 and write_header:
                headers = ['书名', '封面图片链接', '作者', '出版日期', '简介', '评分', '评论数']
                writer.writerow(headers)
            writer.writerows(rows)
        print(f"数据已成功追加到 {filename}")
    except Exception as e:
        print(f"追加数据到 CSV 文件时出现错误: {e}")


def download_images(pic_url_list, bookname_list, local_dir='book_images'):
    """下载书籍封面图片到本地"""
    if not os.path.exists(local_dir):
        os.makedirs(local_dir)

    img_path_list = []
    for i in range(len(pic_url_list)):
        img_url = pic_url_list[i]
        if not img_url:
            img_path_list.append(None)
            continue

        try:
            title = bookname_list[i]
            # 替换文件名中的非法字符
            filename = re.sub(r'[\\/:*?"<>|]', '_', title) + '.jpg'
            local_path = os.path.join(local_dir, filename)

            # 下载图片
            if not os.path.exists(local_path):
                res = requests.get(img_url, stream=True)
                res.raise_for_status()

                with open(local_path, 'wb') as f:
                    for chunk in res.iter_content(chunk_size=8192):
                        f.write(chunk)

                print(f"下载图片: {filename}")
            else:
                print(f"图片已存在: {filename}")

            img_path_list.append(local_path)

            # 随机延时
            time.sleep(random.uniform(0.5, 2))

        except Exception as e:
            print(f"下载图片 {img_url} 时出错: {e}")
            img_path_list.append(None)

    return img_path_list


def upload_to_hdfs(img_path_list, bookname_list, hdfs_client, local_dir='book_images', hdfs_dir='/user/hdfs/book_images'):
    try:
        if not hdfs_client.status(hdfs_dir, strict=False):
            hdfs_client.makedirs(hdfs_dir)

        hdfs_path_list = []
        for i in range(len(img_path_list)):
            local_path = img_path_list[i]
            if not local_path or not os.path.exists(local_path):
                hdfs_path_list.append(None)
                continue

            filename = os.path.basename(local_path)
            hdfs_path = os.path.join(hdfs_dir, filename)

            if not hdfs_client.status(hdfs_path, strict=False):
                hdfs_client.upload(hdfs_path, local_path)
                print(f"已上传到HDFS: {filename}")
            else:
                print(f"HDFS已存在: {filename}")

            hdfs_path_list.append(hdfs_path)


    except Exception as e:
        if "Name node is in safe mode" in str(e):
            print("HDFS 处于安全模式，无法上传文件。请等待安全模式退出后重试。")
        else:
            print(f"上传到HDFS时出错: {e}")
        hdfs_path_list = [None] * len(img_path_list)

    return hdfs_path_list


if __name__ == '__main__':
    ua = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0'}
    hdfs_client = InsecureClient('http://localhost:9870', user='hdfs')  # 替换为实际的 HDFS 地址和用户名
    # 等待安全模式退出
    wait_for_safe_mode_exit(hdfs_client)
    i = 0
    for i in range(0, 7):
        print("开始解析第%d" % (i + 1) + "页")
        url = f'https://book.douban.com/top250?start={i * 25}'
        html = page_request(url, ua)
        info_list = page_parse(html)
        bookname_list, pic_url_list, author_list, publicdate_list, intro_list, rates_list, ratenum_list = info_list

        # 下载图片
        img_path_list = download_images(pic_url_list, bookname_list)

        # 上传图片到 HDFS
        hdfs_path_list = upload_to_hdfs(img_path_list, bookname_list, hdfs_client)

        save_mysql(info_list)
        save_to_csv(info_list)
        print("此页数据解析及导入已完成")
        time.sleep(random.uniform(5, 10))