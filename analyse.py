import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

# 设置中文字体支持
plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False    # 用来正常显示负号

# 读取 CSV 文件
file_path = 'douban_books.csv'
data = pd.read_csv(file_path)

# 转换评分列为数值类型
data['评分'] = pd.to_numeric(data['评分'], errors='coerce')

# 1. 评分折线图
plt.figure(figsize=(10, 6))
plt.plot(data.index+1, data['评分'], marker='o', linestyle='-', color='#3498db')
plt.title('图书评分趋势图', fontsize=14)
plt.xlabel('书籍索引', fontsize=12)
plt.ylabel('评分', fontsize=12)
plt.grid(True, linestyle='--', alpha=0.7)
plt.tight_layout()
plt.savefig('book_rating_trend.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

# 2. 作家出现次数柱状图（只显示前10名）
author_counts = data['作者'].value_counts().head(10)
plt.figure(figsize=(10, 6))
bars = plt.bar(author_counts.index, author_counts.values, color='#2ecc71')
plt.title('作品作家作品数量TOP10', fontsize=14)
plt.xlabel('作家', fontsize=12)
plt.ylabel('作品数量', fontsize=12)
plt.xticks(rotation=45)
plt.grid(True, linestyle='--', alpha=0.7)

# 为柱状图添加数值标签
for bar in bars:
    height = bar.get_height()
    plt.text(bar.get_x() + bar.get_width()/2., height + 0.5,
             f'{height}', ha='center', va='bottom')

plt.tight_layout()
plt.savefig('author_work_count_top10.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()

# 3. 评分占比饼图（新的评分区间：9.0及以下,9.1,9.2,9.3,9.4,9.5,9.6,9.7及以上）
rating_bins = [0, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 10.0]
rating_labels = ['9.0及以下', '9.1', '9.2', '9.3', '9.4', '9.5', '9.6', '9.7及以上']
data['评分区间'] = pd.cut(data['评分'], bins=rating_bins, labels=rating_labels, right=False)
rating_distribution = data['评分区间'].value_counts().sort_index()

plt.figure(figsize=(8, 10))
wedges, texts, autotexts = plt.pie(
    rating_distribution,
    labels=rating_distribution.index,
    autopct='%1.1f%%',
    startangle=90,
    pctdistance=0.85,
    colors=plt.cm.Paired.colors[:len(rating_distribution)]
)
plt.title('豆瓣图书评分分布', fontsize=14)

# 调整饼图内外文本大小
plt.setp(autotexts, size=9, weight="bold")
plt.setp(texts, size=10)

# 确保饼图是圆形
plt.axis('equal')
plt.tight_layout()
plt.savefig('book_rating_distribution.png', dpi=300, bbox_inches='tight')
plt.show()
plt.close()