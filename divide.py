import pandas as pd
import os

def split_csv_by_uid(input_csv_path, output_dir):
    """
    读取大 CSV，按照 UID 将其拆分为多个小 CSV。
    固定：每个文件只包含 1 个用户的数据，且文件名为 {uid}.csv。
    """
    print(f"🚀 开始检查并拆分数据源: {input_csv_path}")
    os.makedirs(output_dir, exist_ok=True)
    
    try:
        # 强制 uid 为字符串，防止被转成科学计数法
        df = pd.read_csv(input_csv_path, dtype={'uid': str}, low_memory=False)
    except FileNotFoundError:
        print(f"❌ 找不到文件: {input_csv_path}")
        return None

    unique_uids = df['uid'].dropna().unique()
    total_uids = len(unique_uids)
    print(f"📊 共发现 {total_uids} 个独立用户 (UID)。准备生成专属 UID 隔离文件...")

    for uid in unique_uids:
        # 核心修改：直接以 uid 命名 CSV 文件
        output_file = os.path.join(output_dir, f"{uid}.csv")
        
        # 如果文件已经存在，跳过（防止每次运行都重新生成）
        if os.path.exists(output_file):
            continue
            
        print(f"📁 正在生成专属数据块: {uid}.csv ...")
        # 筛选出属于这个 UID 的所有行
        user_df = df[df['uid'] == uid]
        # 保存为新的 CSV
        user_df.to_csv(output_file, index=False)
        
    print("✅ CSV 按 UID 拆分任务完成！")
    return output_dir

if __name__ == "__main__":
    # 单独测试 divide.py 用的代码
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(base_dir, "mexican1.csv")
    out_dir = os.path.join(base_dir, "withdraw_user_split_csvs")
    split_csv_by_uid(input_file, out_dir)