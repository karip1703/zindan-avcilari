using System.Net.WebSockets;
using System.Text;
using System.Text.Json;

namespace ZindanAvcilari.Net
{
    /// <summary>
    /// Supabase Realtime "broadcast" kanalına bağlanan küçük istemci (Phoenix kanal protokolü).
    /// Oyuncular aynı oda koduna sahip kanala katılır; bir oyuncunun gönderdiği mesaj diğerlerine iletilir.
    /// Sunucu sadece mesajları taşır; oyunun kurallarını odayı kuran oyuncunun bilgisayarı çalıştırır.
    /// </summary>
    public sealed class RealtimeRoom : IDisposable
    {
        // Mesajları taşıyan Supabase projesi. Bu anahtar "publishable" (herkese açık) anahtardır, gizli değildir.
        private const string Endpoint = "wss://addybsbajyvbdebibltc.supabase.co/realtime/v1/websocket";
        private const string ApiKey = "sb_publishable_lmkfMQuLEUhgQdfkx_xpIg_lCN3iWNw";

        private ClientWebSocket ws;
        private readonly CancellationTokenSource cts = new();
        private readonly SemaphoreSlim sendLock = new(1, 1);
        private string topic, joinRef;
        private int refCounter;
        private TaskCompletionSource<string> joinReply;

        /// <summary>Başka bir oyuncudan mesaj geldi (arka plan iş parçacığında çağrılır).</summary>
        public event Action<JsonElement> MessageReceived;
        /// <summary>Bağlantı koptu (arka plan iş parçacığında çağrılır).</summary>
        public event Action<string> Disconnected;

        public bool IsOpen => ws?.State == WebSocketState.Open;

        private string NextRef() => Interlocked.Increment(ref refCounter).ToString();

        public async Task ConnectAsync(string roomCode)
        {
            ws = new ClientWebSocket();
            ws.Options.KeepAliveInterval = TimeSpan.FromSeconds(20);
            await ws.ConnectAsync(new Uri($"{Endpoint}?apikey={ApiKey}&vsn=1.0.0"), cts.Token);
            _ = Task.Run(ReceiveLoop);

            topic = "realtime:zindan-" + roomCode.ToUpperInvariant();
            joinRef = NextRef();
            joinReply = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
            await SendRaw(new
            {
                topic,
                @event = "phx_join",
                payload = new
                {
                    config = new
                    {
                        broadcast = new { self = false, ack = false },
                        presence = new { key = "" },
                        @private = false
                    }
                },
                @ref = joinRef,
                join_ref = joinRef
            });

            var done = await Task.WhenAny(joinReply.Task, Task.Delay(15000));
            if (done != joinReply.Task) throw new Exception(L.B("Sunucuya bağlanılamadı (zaman aşımı).", "Couldn't connect to the server (timed out)."));
            if (joinReply.Task.Result != "ok") throw new Exception(L.B("Sunucu odaya girişi reddetti: " + joinReply.Task.Result, "The server refused to let us into the room: " + joinReply.Task.Result));

            _ = Task.Run(HeartbeatLoop);
        }

        /// <summary>Odadaki herkese bir mesaj yayınlar.</summary>
        public Task SendAsync(object message) => SendRaw(new
        {
            topic,
            @event = "broadcast",
            payload = new { type = "broadcast", @event = "m", payload = message },
            @ref = NextRef(),
            join_ref = joinRef
        });

        private async Task SendRaw(object frame)
        {
            var bytes = JsonSerializer.SerializeToUtf8Bytes(frame, Protocol.Json);
            await sendLock.WaitAsync();
            try
            {
                if (ws.State == WebSocketState.Open)
                    await ws.SendAsync(bytes, WebSocketMessageType.Text, true, cts.Token);
            }
            finally { sendLock.Release(); }
        }

        private async Task HeartbeatLoop()
        {
            try
            {
                while (!cts.IsCancellationRequested && IsOpen)
                {
                    await Task.Delay(25000, cts.Token);
                    await SendRaw(new { topic = "phoenix", @event = "heartbeat", payload = new { }, @ref = NextRef() });
                }
            }
            catch { /* kapanıyor */ }
        }

        private async Task ReceiveLoop()
        {
            var buffer = new byte[64 * 1024];
            var ms = new MemoryStream();
            string reason = L.B("Bağlantı kapandı.", "The connection closed.");
            try
            {
                while (!cts.IsCancellationRequested && ws.State == WebSocketState.Open)
                {
                    var r = await ws.ReceiveAsync(buffer, cts.Token);
                    if (r.MessageType == WebSocketMessageType.Close) { reason = L.B("Sunucu bağlantıyı kapattı.", "The server closed the connection."); break; }
                    ms.Write(buffer, 0, r.Count);
                    if (!r.EndOfMessage) continue;
                    var data = ms.ToArray();
                    ms.SetLength(0);
                    Handle(data);
                }
            }
            catch (Exception ex) when (!cts.IsCancellationRequested) { reason = L.B("Bağlantı hatası: " + ex.Message, "Connection error: " + ex.Message); }
            catch { return; }
            joinReply?.TrySetResult("bağlantı koptu");
            if (!cts.IsCancellationRequested) Disconnected?.Invoke(reason);
        }

        private void Handle(byte[] data)
        {
            using var doc = JsonDocument.Parse(data);
            var root = doc.RootElement;
            string ev = root.GetProperty("event").GetString();
            if (ev == "phx_reply")
            {
                if (root.TryGetProperty("ref", out var rf) && rf.ValueKind == JsonValueKind.String && rf.GetString() == joinRef)
                {
                    var p = root.GetProperty("payload");
                    string status = p.GetProperty("status").GetString();
                    joinReply.TrySetResult(status == "ok" ? "ok" : p.ToString());
                }
            }
            else if (ev == "broadcast")
            {
                var inner = root.GetProperty("payload");
                if (inner.TryGetProperty("payload", out var msg))
                    MessageReceived?.Invoke(msg.Clone());
            }
            else if (ev == "phx_error" || ev == "phx_close")
            {
                if (root.GetProperty("topic").GetString() == topic)
                    Disconnected?.Invoke(L.B("Oda kanalı kapandı.", "The room channel closed."));
            }
        }

        public void Dispose()
        {
            cts.Cancel();
            try { ws?.Abort(); } catch { }
            ws?.Dispose();
        }
    }
}
