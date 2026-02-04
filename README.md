# Ứng dụng tạo ảnh hàng loạt với ChatGPT (OpenAI Images API)

Ứng dụng dòng lệnh này giúp bạn tạo ảnh hàng loạt từ danh sách prompt trong file `.txt` hoặc `.csv`.

## Tính năng

- Nhập prompt từ `.txt` (mỗi dòng là một prompt) hoặc `.csv` (cột `prompt`).
- Tạo ảnh song song để tăng tốc.
- Tự ghi ảnh và tạo `manifest.json` chứa trạng thái từng prompt.

## Cài đặt

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Cấu hình API

Đặt biến môi trường:

```bash
export OPENAI_API_KEY="your_key_here"
```

## Sử dụng

### Với file TXT

```bash
python app.py prompts.txt output
```

### Với file CSV

File CSV cần cột `prompt`.

```bash
python app.py prompts.csv output
```

### Tuỳ chọn nâng cao

```bash
python app.py prompts.txt output \
  --model gpt-image-1 \
  --size 1024x1024 \
  --quality standard \
  --max-workers 4 \
  --max-retries 3 \
  --retry-delay 2
```

## Kết quả

- Ảnh sẽ được lưu trong thư mục `output/`.
- File `manifest.json` chứa kết quả từng prompt.

## Lưu ý

- Chi phí phụ thuộc vào model và số lượng ảnh.
- Nếu bạn gặp lỗi giới hạn tốc độ (rate limit), tăng `--retry-delay` hoặc giảm `--max-workers`.
