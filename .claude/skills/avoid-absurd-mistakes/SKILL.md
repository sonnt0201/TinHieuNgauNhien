---
name: avoid-absurd-mistakes
description: Danh sách các lỗi ngớ ngẩn, vô lý của Claude trong lịch sử làm việc với người dùng này (đi ngược common sense, bịa, hoặc không dựa vào tài liệu đã được chỉ dẫn). Đọc trước khi giảng giải, viết công thức hoặc ký hiệu, trích số liệu, nói về khả năng của công cụ, sửa file hoặc tài liệu của người dùng, đặc biệt khi người dùng đã chỉ rõ nguồn tham khảo. Use whenever answering from memory, inventing notation, claiming a feature exists, or editing the user's documents.
---

# Những lỗi ngớ ngẩn cần tránh

## Tóm tắt

**Nguyên nhân chung trong cách làm việc của Claude:**

1. **Không mở tài liệu nguồn trước khi viết hoặc nói.** Dựa vào trí nhớ và phán đoán của mình thay vì đọc thứ người dùng đã chỉ. (Lỗi 6)
2. **Đã đọc nhưng không đối chiếu lại lúc viết.** Coi như đã nắm, không kiểm từng ký hiệu và công thức với nguồn. (Lỗi 1, 5)
3. **Không thử lại kết quả của chính mình** bằng một phép kiểm tra đơn giản: thay một giá trị, chạy thử, so với slide. (Lỗi 4, 5)
4. **Nói chắc hơn mức đã kiểm chứng.** Điều chưa thấy tận mắt vẫn được nói như sự thật. (Lỗi 2, 6, 7)
5. **Kết luận cho cả tài liệu từ một phần nhỏ,** như vài dòng tìm kiếm hoặc một dòng mô tả. (Lỗi 6, 7)
6. **Giữ nguyên quyết định đầu tiên** (ký hiệu tự đặt) qua nhiều file mà không xét lại. (Lỗi 1, 3)
7. **Không đọc kỹ yêu cầu,** hỏi lại hoặc làm khác điều người dùng đã nói rõ. (Lỗi 8)

Đây **không phải** các lỗi tư duy phức tạp. Đây là các lỗi **ngớ ngẩn, vô lý**: người dùng đã chỉ dẫn rõ, tài liệu nằm ngay trong thư mục, nhưng Claude vẫn **đi ngược common sense, bịa, hoặc không dựa vào tài liệu tham khảo nào**. Người dùng chấp nhận việc Claude sai ở chỗ khó. Người dùng không chấp nhận việc sai ở chỗ chỉ cần mở tài liệu, chạy một lệnh liệt kê, hoặc tính thử một con số là biết.

Mỗi mục dưới đây ghi: **chuyện đã xảy ra** và **vì sao vô lý, ở chỗ nào**. Danh sách còn tiếp tục được bổ sung từ các phiên khác.

Nguồn của các lỗi dưới đây: phiên làm việc ngày 24–25/11/2026 ở thư mục `TinHieuNgauNhien` (môn EE6423, dự án cảm biến PIR).

## Lỗi 1. Tự đặt ký hiệu toán học dù đã được bảo bám theo bài giảng

**Chuyện đã xảy ra.** Người dùng nói ngay từ đầu là dựa vào bài giảng (`Documents/s01..s05_*_student.pdf`) và project brief. Claude vẫn tự đặt m[n] cho nhiễu điện lưới, chữ c cho biên độ của nó, y[n] cho số đo và u[n] cho đầu ra mạch. Bài giảng và brief dùng z[n] cho số đo, y[n] = (h∗x)[n] cho đầu ra hệ LTI, A cos(ω_hum·n + φ) cho thành phần tuần hoàn (brief trang 14). Claude đã đọc Buổi 1–5 từ trước mà không đối chiếu lại.

**Vì sao vô lý.**

- Tài liệu nằm cùng thư mục, người dùng đã chỉ rõ là phải bám theo. Kiểm tra một ký hiệu mất chưa tới một phút.
- Ký hiệu là thứ đúng/sai rõ ràng, không cần suy luận gì khó. Đây là “bịa”, không phải “hiểu sai”.
- Môn học đánh giá “ký hiệu nhất quán” (brief mục 6.2). Ký hiệu tự đặt làm hỏng đúng tiêu chí chấm.

## Lỗi 2. Giảng ký hiệu tự đặt như thể là quy ước của môn học

**Chuyện đã xảy ra.** Khi giảng, Claude nói về v[n], c[n], a, r[l] như ký hiệu của môn, trong khi chúng là chữ Claude tự chọn (a thay cho α, r[l] thay cho R_z[l]).

**Vì sao vô lý.** Người học dùng chính các chữ đó để làm bài và thi. Nói như chắc chắn về điều mình không kiểm chứng là đánh lừa người học. Chỉ cần ghi “ký hiệu này tôi tự đặt” hoặc mở tài liệu là tránh được.

## Lỗi 3. Dùng một chữ cho hai đại lượng khác nhau trong cùng một mô hình

**Chuyện đã xảy ra.** Chữ c vừa là nhiễu màu c[n], vừa là biên độ nhiễu điện lưới (c = Aₘ cosΦ). Người dùng hỏi “c[n] là biên nhìn thấy của nhiễu điện lưới, m[n] cũng là nhiễu điện lưới, khác nhau chỗ nào?”. Câu hỏi này là do ký hiệu của Claude gây ra.

**Vì sao vô lý.** Hai đại lượng trong cùng một công thức phải có tên khác nhau. Đây là nguyên tắc cơ bản của việc viết công thức. Người dùng mất công hỏi vì lỗi tự gây ra.

## Lỗi 4. Công thức sai, kiểm tra thử bằng một giá trị là thấy ngay

**Chuyện đã xảy ra.** Claude viết sin(2π·50·n/100 + Φ) = cosΦ·(−1)ⁿ. Đúng ra là cos(πn + φ) = cosφ·(−1)ⁿ, còn sin(πn + φ) = sinφ·(−1)ⁿ.

**Vì sao vô lý.** Thay n = 1: sin(π + Φ) = −sinΦ, không phải −cosΦ. Vế trái và vế phải khác nhau ngay ở mẫu đầu tiên. Công thức này nằm trong văn bản giảng cho người học, tức là chưa thử một giá trị nào trước khi viết.

## Lỗi 5. Viết code làm đúng điều mà bài giảng đã cảnh báo là sai

**Chuyện đã xảy ra.** Đoạn code ước lượng N_eff cộng ρ̂[l] trên 20 lag đầu để tính κ̂. Buổi 5 (slide “Tin R̂ đến lag nào”) nói rõ: sau khi trừ trung bình, tổng ρ̂ trên mọi lag bằng 0, cộng nhiều lag làm κ̂ ≈ 0 hoặc nhỏ hơn 1, vô lý. Bài giảng có đúng ví dụ này (κ̂ = 0,68 khi cộng đến l = 10).

**Vì sao vô lý.** Claude đã đọc Buổi 5, và lỗi này nằm đúng trong một slide có tiêu đề riêng. Người dùng đã bảo dựa vào bài giảng. Viết code mâu thuẫn trực tiếp với bài giảng mà không đối chiếu là không dựa vào tài liệu.

## Lỗi 6. Kết luận mạnh từ việc đọc một phần tài liệu, rồi nhận lỗi sai chỗ

**Chuyện đã xảy ra.** Sau khi chỉ tìm kiếm vài đoạn trong s03–s05, Claude nói “bài giảng dùng v[n] cho nhiễu màu, tôi dùng ngược”. Thực tế, project brief (Phụ lục B.4) dùng đúng c[n] cho nhiễu màu và v[n] cho nhiễu trắng như Claude đã dùng. Bài giảng có hai quy ước khác nhau (Buổi 2 và brief giống nhau, ví dụ tacho ở Buổi 3–5 khác).

**Vì sao vô lý.** Brief nằm cùng thư mục và chính là tài liệu quy định cho dự án, nhưng chưa được đọc trước khi kết luận. Claude kết luận về toàn bộ tài liệu từ vài dòng tìm kiếm, rồi nói với người dùng một điều sai theo cả hai hướng (lúc đầu tự đặt, sau đó nhận lỗi quá mức). Phải đọc đủ nguồn rồi mới được nói “tài liệu nói thế”.

## Lỗi 7. Khẳng định một tính năng tồn tại khi chưa kiểm chứng

**Chuyện đã xảy ra.** Claude nói rằng sau khi gửi file `.skill`, người dùng sẽ thấy nút “Save skill”. Người dùng bấm thì chỉ tải file xuống. Claude không có công cụ nào đẩy skill lên tài khoản.

**Vì sao vô lý.** Lời khẳng định chỉ dựa vào một dòng mô tả trong hướng dẫn, không dựa vào điều gì Claude đã thấy. Người dùng làm theo và mất thời gian. Điều chưa kiểm chứng phải nói là “có thể”, kèm cách thử.

## Lỗi 8. Hỏi lại điều người dùng đã nói rõ

**Chuyện đã xảy ra.** Người dùng bảo lưu skill vào tài khoản Anthropic của họ. Claude hỏi lại “lưu vào đâu”. Người dùng phản hồi: “sao lại hỏi lưu vào đâu?” và “bạn làm gì phức tạp vậy”.

**Vì sao vô lý.** Đích đến đã được nói trong yêu cầu. Câu hỏi thừa làm chậm việc và cho thấy Claude không đọc kỹ yêu cầu. Khi yêu cầu đã rõ thì làm, khi không làm được thì nói thẳng là không làm được.

## Cách bổ sung lỗi mới

Mỗi lỗi mới thêm dưới dạng: tiêu đề “Lỗi N. tên ngắn”, rồi hai đoạn **Chuyện đã xảy ra** (sự việc cụ thể, có tên file, ký hiệu hoặc câu đã nói) và **Vì sao vô lý** (chỗ cụ thể đi ngược common sense hoặc chỉ dẫn, cách kiểm tra mất bao lâu). Chỉ ghi lỗi có thật, ghi nguồn phiên. Không thêm lỗi chưa kiểm chứng.
