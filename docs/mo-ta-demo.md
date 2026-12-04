# Mô tả dự án Pixel Chess

## 1. Giới thiệu

**Pixel Chess** là ứng dụng cờ vua được xây dựng bằng Python. Dự án kết hợp giao diện đồ họa phong cách pixel với hai chế độ chơi: đấu với máy thông qua Stockfish và đấu trực tuyến với người chơi khác theo mô hình client–server.

Ứng dụng hướng tới trải nghiệm chơi cờ dễ tiếp cận: người chơi có thể chọn độ khó, màu quân, thời gian thi đấu và thao tác bằng chuột. Với chế độ online, hai người có thể tạo phòng, tham gia phòng, nhắn tin và tiếp tục ván đấu khi kết nối tạm thời bị gián đoạn.

Mục tiêu kỹ thuật của dự án là kết hợp xử lý giao diện, luật cờ và lập trình mạng trong một ứng dụng có cấu trúc phân lớp rõ ràng.

## 2. Các công nghệ sử dụng

| Công nghệ | Vai trò |
|---|---|
| **Python** | Ngôn ngữ phát triển ứng dụng và máy chủ |
| **pygame-ce** | Xây dựng giao diện, xử lý thao tác và phát âm thanh |
| **python-chess** | Biểu diễn bàn cờ, kiểm tra nước đi và xử lý luật cờ vua |
| **Stockfish** | Phân tích thế cờ và đưa ra nước đi cho đối thủ máy |
| **Socket TCP và UDP** | TCP điều khiển ván đấu; UDP truyền tin nhắn chat |
| **Threading và queue** | Xử lý kết nối mạng và tác vụ nền, giúp vòng lặp giao diện tiếp tục phản hồi |
| **SQLite** | Lưu thông tin tài khoản |
| **Tailscale** | Tạo kết nối mạng riêng giữa các máy khi thử nghiệm từ xa |

## 3. Các chức năng chính

### 3.1. Chơi với máy

Người chơi có thể bắt đầu một ván cờ với Stockfish và lựa chọn:

- **Độ khó:** Easy, Normal hoặc Hard, tương ứng với độ sâu tìm kiếm 5, 10 và 15 ply.
- **Màu quân:** trắng hoặc đen. Quân trắng luôn đi trước.
- **Thời gian:** 5, 10, 15 phút cho mỗi bên hoặc không giới hạn.

Người chơi chọn quân và ô đích bằng chuột. Ứng dụng hiển thị các nước đi hợp lệ và xử lý các tình huống như phong cấp, chiếu hết, hết nước đi và hòa.

Dự án ưu tiên sử dụng Stockfish chạy trên máy. Nếu không có engine local, ứng dụng có thể gửi thế cờ tới dịch vụ StockfishOnline qua HTTPS để lấy nước đi; lựa chọn này cần kết nối Internet.

### 3.2. Chơi trực tuyến

Ở chế độ online, người chơi nhập địa chỉ máy chủ và có thể:

- **Tạo phòng** với thời gian thi đấu được chọn.
- **Vào phòng bằng mã** do người tạo phòng cung cấp.
- **Xem danh sách phòng đang chờ** trên máy chủ đã chọn và tham gia một phòng.
- Sao chép mã phòng bằng cách nhấn vào mã và dán mã vào ô nhập.

Khi tạo phòng, người chơi được đưa vào bàn cờ chờ đối thủ. Trong lúc chờ, bàn cờ chỉ hiển thị quân của người tạo phòng; khi người thứ hai tham gia, ván đấu bắt đầu.

Trong ván online, hai người chơi có thể xem đồng hồ, lịch sử nước đi, đầu hàng sau khi xác nhận và đề nghị chơi ván mới khi ván kết thúc. Nếu đối thủ từ chối ván mới, người đó rời phòng và người còn lại có thể chờ người chơi khác.

### 3.3. Chat trong ván đấu

Hai người chơi có thể nhắn tin với nhau khi ván online đang diễn ra. Nút **Chat** chuyển đổi panel bên phải giữa cửa sổ chat và lịch sử nước đi; nhấn lại để đổi về.

Mỗi tin nhắn có giới hạn 500 ký tự. Client giữ tối đa 100 tin gần nhất trong bộ nhớ. Tin nhắn bị bỏ lỡ trong thời gian mất kết nối hiện chưa được khôi phục.

### 3.4. Phát hiện mất kết nối và kết nối lại

Trong ván online, client và server dùng cơ chế **heartbeat** để theo dõi kết nối. Client gửi thông điệp kiểm tra định kỳ; khi không còn nhận phản hồi trong thời gian quy định, kết nối được coi là đã mất.

Server giữ chỗ và trạng thái ván trong **60 giây** để người chơi có thể kết nối lại. Khi kết nối lại thành công, server gửi trạng thái hiện tại để client khôi phục bàn cờ, lượt đi và đồng hồ. Đồng hồ ván đấu vẫn tiếp tục chạy trong thời gian mất kết nối.

Phiên kết nối lại được nhận diện bằng token đã lưu; chỉ biết mã phòng không đồng nghĩa với việc có thể nhận lại vị trí của người chơi cũ.

## 4. Kiến trúc hệ thống

Dự án sử dụng kiến trúc **client–server**. Mỗi phía được chia thành các thành phần theo trách nhiệm:

```text
Người chơi
    │
    ▼
Client: giao diện + điều khiển ván + kết nối TCP/UDP
    │
    │  Điều khiển qua TCP; chat qua UDP
    ▼
Server: quản lý phòng + kiểm tra ván cờ
    │
    ├── python-chess: luật và trạng thái ván
    └── SQLite: tài khoản
```

### Client

Client chịu trách nhiệm hiển thị bàn cờ, menu, đồng hồ và chat; nhận thao tác từ người chơi; kết nối tới server hoặc Stockfish.

Các thư mục chính:

- `client/gui/`: giao diện, màn hình, bàn cờ và tài nguyên.
- `client/input/`: xử lý thao tác chuột.
- `client/game/`: trạng thái hiển thị và điều phối ván.
- `client/ai/`: kết nối với Stockfish.
- `client/net/`: kết nối TCP, cấu hình server và lưu phiên.

### Server

Server quản lý phòng, người chơi và trạng thái ván online. Máy chủ dùng `python-chess` để kiểm tra lượt và tính hợp lệ của nước đi, sau đó gửi trạng thái đã xác nhận về client.

Phòng và phiên kết nối lại hiện được giữ trong bộ nhớ RAM của server; tài khoản được lưu bằng SQLite.

### Shared

`shared/protocol.py` định nghĩa giao thức dùng chung. Thông điệp TCP gồm phần độ dài 4 byte và nội dung JSON mã hóa UTF-8; chat UDP dùng datagram JSON.

## 5. Luồng xử lý một nước đi online

1. Người chơi chọn quân và ô đích trên client.
2. Client tạo yêu cầu nước đi và gửi tới server cùng phiên bản trạng thái ván hiện tại.
3. Server kiểm tra người gửi, lượt chơi, phiên bản và tính hợp lệ của nước đi.
4. Nếu hợp lệ, server cập nhật bàn cờ, đồng hồ và phiên bản ván.
5. Server gửi trạng thái đã xác nhận cho các client để cập nhật giao diện.

Nhờ đó, **server là nguồn trạng thái chính của ván online**, giúp hai bên dựa trên cùng một kết quả xử lý luật.

## 6. Kịch bản demo đề xuất

### Chuẩn bị

- Một máy chạy server; hai cửa sổ hoặc hai máy chạy client.
- Nếu dùng hai máy khác mạng LAN, kết nối chúng qua Tailscale và bảo đảm client truy cập được địa chỉ Tailscale của máy server.
- Chuẩn bị Stockfish local nếu muốn demo chế độ chơi với máy mà không phụ thuộc dịch vụ ngoài.

### Trình tự demo

1. **Giới thiệu giao diện:** mở ứng dụng, giới thiệu menu và chế độ chơi.
2. **Chơi với máy:** chọn độ khó, màu quân và thời gian; thực hiện một vài nước đi để minh họa phản hồi của Stockfish.
3. **Tạo phòng online:** mở server, vào chế độ online, nhập địa chỉ server và tạo phòng.
4. **Tham gia phòng:** dùng client còn lại xem danh sách phòng hoặc nhập mã phòng.
5. **Chơi thử:** thực hiện một vài nước đi, quan sát bàn cờ, đồng hồ và lịch sử nước đi ở hai phía.
6. **Chat:** mở panel chat, gửi tin nhắn, sau đó chuyển lại lịch sử nước đi.
7. **Kết nối lại:** ngắt kết nối một client rồi kết nối lại trong thời gian giữ phiên; quan sát trạng thái ván được khôi phục.
8. **Kết thúc và chơi lại:** đầu hàng, xác nhận kết quả, sau đó gửi lời mời ván mới.

## 7. Tình trạng và hướng phát triển

Theo `plan.md`, dự án đã có các chức năng chơi với bot, chơi online qua TCP, danh sách phòng, reconnect và chat qua UDP. Luồng chơi online và danh sách phòng đã được kiểm thử thủ công trên hai máy qua Tailscale; chat UDP cần được kiểm thử riêng.

Những phần cần tiếp tục kiểm thử gồm chat trên hai máy, các trường hợp biên của reconnect, đồng hồ và tích hợp bot. Lưu lịch sử ván dạng PGN và đóng gói Docker là các hướng phát triển về sau.

**Lưu ý khi demo:** kết nối TCP/UDP của game hiện chưa có TLS/DTLS, vì vậy nên dùng mạng tin cậy hoặc Tailscale thay vì mở server trực tiếp ra Internet công cộng.
