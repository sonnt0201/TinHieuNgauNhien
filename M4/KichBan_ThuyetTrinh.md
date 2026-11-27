# Kịch bản thuyết trình M4: Lọc Wiener và Kalman cho tín hiệu PIR

Tổng thời lượng khoảng 9 phút 50 giây (tốc độ nói khoảng 140 từ/phút). Brief mục 7.4 giới hạn video tối đa 10 phút, phần vượt quá không được tính, nên kịch bản dừng ở 10 phút. Nếu cần nói đủ 12 phút (ví dụ khi trình bày trực tiếp), thêm các ý trong mục "Phần mở rộng" ở cuối.

Ký hiệu người nói: **[Sơn]** Nguyễn Thái Sơn, **[Đức]** Vũ Minh Đức. Đức trình bày toàn bộ trừ phần Kalman; Sơn chỉ trình bày phần Kalman (cột Kalman ở slide 6 và slide 10), theo yêu cầu của brief mục 7.4 là mỗi người nói phần mình làm chính. Sơn nói khoảng 1 phút 35 giây, Đức khoảng 8 phút 15 giây.

| Slide | Nội dung | Người nói | Thời gian |
|---|---|---|---|
| 1 | Tiêu đề | Đức | 0:20 |
| 2 | Bài toán, mô hình số đo | Đức | 0:50 |
| 3 | Hiệu chuẩn: tự tương quan | Đức | 0:50 |
| 4 | Hiệu chuẩn: bảng tham số | Đức | 0:50 |
| 5 | Các phương án so sánh | Đức | 0:50 |
| 6 | Wiener, Kalman, độ nhạy | Đức rồi Sơn | 1:20 |
| 7 | Monte Carlo | Đức | 1:00 |
| 8 | Bảng kết quả | Đức | 0:50 |
| 9 | Bản ghi thật | Đức | 0:50 |
| 10 | Innovation | Sơn | 0:50 |
| 11 | Kết luận | Đức | 0:50 |
| 12 | Phân công | Đức | 0:20 |
| 13 | Cảm ơn | Đức | 0:10 |

---

## Slide 1 (0:20) [Đức]

Xin chào thầy và các bạn. Em là Vũ Minh Đức, cùng với bạn Nguyễn Thái Sơn. Nhóm em báo cáo bài tập lớn môn Xử lý tín hiệu ngẫu nhiên: lọc nhiễu tín hiệu của một nút cảm biến hồng ngoại thụ động PIR bằng hai bộ lọc, Wiener và Kalman.

## Slide 2 (0:50) [Đức]

Hệ của nhóm là mảng 5 cảm biến PIR D203S. Người đi qua tạo ra chuyển động x[n], đi qua mạch khuếch đại và lọc thành y[n], rồi ADC 12 bit lấy mẫu 100 Hz cho ra số đo z[n].

Mô hình số đo một kênh là z[n] bằng y[n] cộng b, cộng c[n], cộng v[n]. Trong đó b là mức nghỉ của từng kênh. c[n] là nhiễu màu, mô hình AR(1) với hệ số alpha. v[n] là nhiễu trắng. Thành phần điện lưới 50 Hz ở tần số 100 Hz bị gập về đúng tần số Nyquist, nhưng đo được chỉ khoảng 0,2 LSB nên nhóm bỏ qua.

Bài toán là ước lượng y[n], tức chuyển động ở đầu ra mạch, từ z[n]. Nhóm không ước lượng x[n] ở ngõ vào vì như vậy phải đưa cả đáp ứng của mạch vào mô hình.

## Slide 3 (0:50) [Đức]

Để biết nhiễu thế nào, nhóm dùng các đoạn có nhãn id0, tức lúc không có người trong vùng. Có 1803 đoạn-kênh dài từ 2 giây trở lên, nằm trong dải 1300 đến 1600 LSB. Nhóm chia đôi ngẫu nhiên: một nửa để hiệu chuẩn và chọn tham số, một nửa chỉ để kiểm tra.

Hình là tự tương quan chuẩn hóa của đoạn nghỉ ở 5 kênh. Hệ số tự tương quan ở độ trễ 1 khoảng 0,92 đến 0,96, nghĩa là nhiễu là nhiễu màu mạnh, không phải nhiễu trắng. Đường tự tương quan giảm chậm hơn mô hình AR(1), nên AR(1) chỉ là mô hình gần đúng. Đây là một hạn chế mà nhóm sẽ quay lại ở phần kiểm tra innovation.

## Slide 4 (0:50) [Đức]

Từ các đoạn nghỉ, nhóm ước lượng tham số cho từng kênh. Mức nghỉ b khoảng 1470 đến 1484 LSB. Hệ số alpha từ 0,89 đến 0,96, kèm khoảng tin cậy 95% tính bằng bootstrap theo đoạn, khá hẹp. Phương sai sigma_e bình phương từ 38 đến 88 LSB bình phương.

Có một chi tiết: phương sai nhiễu trắng ước lượng ra không dương ở 3 kênh, nên nhóm đặt R bằng 1/12 LSB bình phương, đúng bằng phương sai lượng tử hóa của ADC. Thành phần 50 Hz ở mọi kênh chỉ từ 0,17 đến 0,24 LSB.

## Slide 5 (0:50) [Đức]

Brief yêu cầu ít nhất hai phương án, không tính baseline. Nhóm so sánh hai bộ lọc: Wiener FIR và Kalman, đúng cặp mà brief nêu làm ví dụ.

Có hai baseline. Một là số đo thô, chỉ trừ b. Hai là trung bình trượt M mẫu, và quét ra M bằng 1, tức là không làm trơn. Wiener là bộ lọc FIR nhân quả, tham số M. Kalman có trạng thái ba chiều: y_k, y_k trừ 1 và c_k, trong đó y là AR(2) quanh 1,5 Hz và c là AR(1) của nhiễu màu. Chi tiết Kalman do bạn Sơn trình bày ở slide 6.

Các tham số q và M được chọn trên nửa hiệu chuẩn bằng cách quét lưới, lấy giá trị cho RMSE nhỏ nhất.

## Slide 6 (1:20)

**[Đức]** (cột trái, 0:35) Bộ lọc Wiener ước lượng y[n] bằng tổ hợp tuyến tính của M số đo gần nhất. Hệ số h_W giải từ phương trình Wiener–Hopf, ma trận Toeplitz dựng từ tự tương quan R_d của số đo khi có người, 627 đoạn mỗi kênh. Vế phải là R_y bằng R_d trừ R_{c+v}, trong đó R_{c+v} là tự tương quan của nhiễu lấy từ đoạn nghỉ. Kết quả là chọn M bằng 1: bộ lọc chỉ còn một hệ số, từ 0,94 đến 0,98. M lớn hơn làm RMSE tăng, vì tự tương quan của chuyển động thật khác xung dùng để chấm.

**[Sơn]** (cột phải, 0:45) Với Kalman, mỗi mẫu có hai bước: dự đoán từ mô hình, rồi cập nhật bằng số đo mới qua hệ số K, theo innovation z trừ H nhân x. K lớn thì bộ lọc bám số đo, K nhỏ thì bộ lọc tin dự đoán. Tham số q là phương sai nhiễu quá trình của y. Hình dưới cho thấy độ nhạy: q quá nhỏ làm bộ lọc nén tín hiệu và RMSE tăng mạnh, tốt nhất quanh q bằng 10. Nhân R từ 0,1 đến 10 lần gần như không đổi RMSE, vì phần nhiễu màu đã nằm trong trạng thái. Cả hai bộ lọc đều do nhóm tự lập trình bằng NumPy.

## Slide 7 (1:00) [Đức]

Dữ liệu thật có người không có giá trị thật của y[n], nên nhóm dùng Monte Carlo trên dữ liệu bán thực. Mỗi lần thử, nhóm lấy một đoạn nghỉ thật làm nhiễu, chèn vào một xung chuyển động đã biết: sin 0,5 đến 3 Hz có cửa sổ, đi qua mô hình mạch, đỉnh từ 49 đến 638 LSB, khoảng giá trị đo được khi có người đi qua. Xung này là đáp án y[n], từ đó tính RMSE.

Nhóm chạy 4510 lần thử trên nửa kiểm tra, tham số đã cố định từ nửa hiệu chuẩn, seed cố định 6423. Biểu đồ cột cho RMSE trung bình kèm khoảng tin cậy 95%: số đo thô khoảng 21,4 LSB, Wiener khoảng 21,0, Kalman khoảng 20,6.

## Slide 8 (0:50) [Đức]

Bảng cho số cụ thể. Số đo thô 21,44 cộng trừ 0,40 LSB. Wiener 20,97, cải thiện 0,12 dB, tốt hơn số đo thô ở 81% số lần thử. Kalman 20,58 cộng trừ 0,36, giảm RMSE khoảng 4%, tốt nhất ở cả 5 kênh.

Cần nói thẳng là mức cải thiện nhỏ: chỉ khoảng 0,1 dB, và khoảng 28% số lần thử Kalman còn kém số đo thô. Khoảng tin cậy của Kalman và số đo thô không chồng nhau, nên cải thiện 4% là có ý nghĩa thống kê. Với Wiener, khoảng tin cậy chồng với số đo thô. Nhóm chưa kiểm định riêng Wiener với Kalman. Lý do cải thiện nhỏ là nhiễu màu nằm cùng dải tần dưới 5 Hz với chuyển động, nên bộ lọc khó tách mà không làm méo tín hiệu.

## Slide 9 (0:50) [Đức]

Đây là một bản ghi thật, kịch bản tb/cot3, kênh Center. Đường xám là số đo trừ mức nghỉ, đường vàng là Wiener, đường đỏ là Kalman. Vùng tô là lúc có người trong lưới.

Đoạn nghỉ gần như giữ nguyên. Ở đỉnh lớn nhất, biên độ giảm từ 793 xuống khoảng 746 LSB với Wiener, khoảng 6%, và xuống khoảng 710 với Kalman, khoảng 10%. Trên dữ liệu thật không có giá trị thật, nên chưa biết phần giảm này là bỏ nhiễu hay làm méo tín hiệu. Đó là lý do cần Monte Carlo ở slide trước.

## Slide 10 (0:50) [Sơn]

Trên dữ liệu thật không có giá trị thật của y[n], nên theo brief mục 5.4 nhóm dùng thêm một chỉ số không cần giá trị thật: innovation của Kalman. Chỉ số này không đo bộ lọc chính xác đến đâu, mà kiểm tra mô hình của bộ lọc có nhất quán với dữ liệu hay không. Độ chính xác đã được chấm bằng Monte Carlo ở slide 7. Nếu mô hình đúng, innovation chuẩn hóa có trung bình 0, phương sai 1 và là nhiễu trắng.

Kết quả trên đoạn nghỉ của nửa kiểm tra: trung bình gần 0, nhưng phương sai chuẩn hóa chỉ từ 0,54 đến 0,63, nhỏ hơn 1. Tự tương quan của innovation ở nhiều độ trễ nằm ngoài dải cộng trừ 1,96 trên căn N. Nghĩa là innovation chưa trắng, mô hình nhiễu chưa đủ tốt, chủ yếu vì AR(1) chưa khớp tự tương quan thật. Mô hình ước lượng nhiễu hơi lớn hơn thực tế.

## Slide 11 (0:50) [Đức]

Kết luận. Một, nhiễu lúc nghỉ là nhiễu màu mạnh, phổ dồn dưới 5 Hz, cùng dải với chuyển động; thành phần 50 Hz không đáng kể. Hai, Kalman tốt nhất ở cả 5 kênh, giảm RMSE khoảng 4%; Wiener đứng thứ hai, khoảng 2%. Trung bình trượt không cải thiện.

Hạn chế: AR(1) chưa khớp, nên thử AR bậc cao hơn cho c[n]. Nhóm ước lượng ở ngõ ra mạch, chưa khử đáp ứng h. Với Wiener, cần mô hình R_y sát thực tế hơn. Nhóm cũng chưa làm lọc thích nghi LMS hay RLS.

## Slide 12 (0:20) [Đức]

Về phân công: thống kê, mô hình và các phần chung nhóm cùng làm. Bộ lọc Wiener và Monte Carlo do em làm chính. Bộ lọc Kalman, độ nhạy theo Q, R và kiểm tra innovation do bạn Sơn làm chính.

## Slide 13 (0:10) [Đức]

Em xin cảm ơn thầy và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.

---

## Phần mở rộng (thêm khoảng 2 phút nếu nói trực tiếp, không đưa vào video)

- **Slide 2, vì sao 50 Hz gập về Nyquist:** ở fs bằng 100 Hz, ω_hum bằng π, nên thành phần lưới là A cos φ nhân (−1)^n, hai mẫu mỗi chu kỳ. Biên độ đo được nhỏ nên không đưa vào bộ lọc. (+0:20)
- **Slide 4, phương pháp ước lượng:** tham số lấy từ R̂[l] chia N, pooled qua các đoạn: alpha bằng R̂[2] chia R̂[1], sigma_c bình phương bằng R̂[1] chia alpha, sigma_e bình phương bằng sigma_c bình phương nhân (1 trừ alpha bình phương). Đây là phương pháp moment, không phải LS hay ML. (+0:30)
- **Slide 6, Kalman:** P_k và K_k không phụ thuộc số đo vì F, H, Q, R không đổi; code tính K một lần rồi áp dụng cho nhiều chuỗi cùng lúc. (+0:20)
- **Slide 8, độ lệch chuẩn và giả thiết:** bộ lọc chỉ dùng thống kê bậc hai; tính tối ưu tổng quát của Kalman cần nhiễu Gaussian, điều nhóm chưa kiểm tra. (+0:30)
- **Slide 11, vì sao không dùng LMS hoặc RLS:** hiện báo cáo chưa có lập luận về việc có cần thích nghi hay không; nên chuẩn bị câu trả lời cho phần hỏi đáp. (+0:20)

## Câu hỏi có thể gặp ở buổi hỏi đáp

- **Vì sao Wiener chọn M bằng 1?** Tự tương quan của chuyển động thật khác xung giả lập dùng để chấm, M lớn làm RMSE tăng từ 21,77 lên khoảng 23,4 trên nửa hiệu chuẩn.
- **Vì sao Kalman chỉ cải thiện 4%?** Nhiễu màu cùng dải tần với chuyển động, nên bộ lọc khó tách.
- **Dữ liệu thật không có giá trị thật thì đánh giá thế nào?** Innovation (brief mục 5.4) và mô phỏng bán thực: đoạn nghỉ thật cộng xung đã biết.
- **Bỏ thành phần 50 Hz có đúng không?** Đo được 0,17 đến 0,24 LSB, nhỏ hơn nhiều so với độ lệch chuẩn nhiễu khoảng 21 đến 28 LSB.
- **Có cần thích nghi không?** Chưa có số liệu kiểm tra tham số đổi theo thời gian; trả lời bằng lập luận và nêu rõ là chưa kiểm chứng.
