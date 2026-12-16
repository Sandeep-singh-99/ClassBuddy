import { useState, useRef, useEffect } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import { Send, MessageSquare, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { MessageBubble } from "./components/MessageBubble";
import { useAppDispatch, useAppSelector } from "@/hooks/hooks";
import {
  fetchMessages,
  sendMessage,
  setActiveGroup,
  addMessage,
  clearMessages,
} from "@/redux/slice/chatSlice";

export default function Chat() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const groupId = searchParams.get("groupId");
  const scrollRef = useRef<HTMLDivElement>(null);

  const dispatch = useAppDispatch();
  const { messages, activeGroup, groups, messageLoading, sendLoading, loading } = useAppSelector(
    (state) => state.chat
  );
  const { user } = useAppSelector((state) => state.auth);

  const [inputValue, setInputValue] = useState("");
  const [wsStatus, setWsStatus] = useState<"connecting" | "connected" | "disconnected">("disconnected");

  // Current logged in user ID for message alignment
  const currentUserId = user?.id || user?.sub;

  // Sync URL groupId with Redux activeGroup and fetch messages
  useEffect(() => {
    if (groupId) {
      dispatch(clearMessages()); // Clear previous messages immediately
      if (!activeGroup || activeGroup.id !== groupId) {
        // If groups are loaded, find and set active group
        const group = groups.find((g) => g.id === groupId);
        if (group) {
          dispatch(setActiveGroup(group));
        }
      }
      // Always fetch messages when groupId changes
      dispatch(fetchMessages(groupId));
    }
  }, [groupId, groups, dispatch]);

  // WebSocket Connection with exponential-backoff reconnection & heartbeat
  useEffect(() => {
    if (!groupId) return;

    const rawBaseUrl =
      import.meta.env.VITE_API_BASE_URL || `${window.location.origin}/api/v1`;
    const cleanBaseUrl = rawBaseUrl.replace(/\/+$/, "").replace(/\/api\/v1$/, "");
    const resolvedBase = cleanBaseUrl.startsWith("/")
      ? `${window.location.origin}${cleanBaseUrl}`
      : cleanBaseUrl;
    const wsUrl = resolvedBase.replace(/^https:\/\//, "wss://").replace(/^http:\/\//, "ws://");
    const socketUrl = `${wsUrl}/api/v1/group-messages/ws/${groupId}`;

    let ws: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let heartbeatTimer: ReturnType<typeof setInterval> | null = null;
    let attempt = 0;
    let disposed = false;

    const clearTimers = () => {
      if (reconnectTimer) {
        clearTimeout(reconnectTimer);
        reconnectTimer = null;
      }
      if (heartbeatTimer) {
        clearInterval(heartbeatTimer);
        heartbeatTimer = null;
      }
    };

    const connect = () => {
      if (disposed) return;
      setWsStatus("connecting");
      ws = new WebSocket(socketUrl);

      ws.onopen = () => {
        attempt = 0;
        setWsStatus("connected");
        heartbeatTimer = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "ping" }));
          }
        }, 30000);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data?.type === "pong") return;
          dispatch(addMessage(data));
        } catch (error) {
          console.error("Failed to parse WS message", error);
        }
      };

      ws.onerror = () => {
        setWsStatus("disconnected");
      };

      ws.onclose = () => {
        clearTimers();
        setWsStatus("disconnected");
        if (!disposed) {
          const delay = Math.min(1000 * Math.pow(2, attempt), 30000);
          attempt += 1;
          reconnectTimer = setTimeout(connect, delay);
        }
      };
    };

    connect();

    return () => {
      disposed = true;
      clearTimers();
      ws?.close();
    };
  }, [groupId, dispatch]);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    const scrollToBottom = () => {
      if (scrollRef.current) {
        const viewport = scrollRef.current.querySelector(
          "[data-radix-scroll-area-viewport]"
        );
        if (viewport) {
          viewport.scrollTop = viewport.scrollHeight;
        }
      }
    };

    // Scroll immediately
    scrollToBottom();

    // Scroll again after a short delay to account for image loading or layout shifts
    const timeoutId = setTimeout(scrollToBottom, 100);

    return () => clearTimeout(timeoutId);
  }, [messages, activeGroup]); // Also trigger on activeGroup change

  const handleSendMessage = async () => {
    const trimmed = inputValue.trim();
    if (!trimmed || !groupId || sendLoading) return;

    try {
      await dispatch(sendMessage({ groupId, message: trimmed })).unwrap();
      setInputValue("");
    } catch (err) {
      toast.error(typeof err === "string" ? err : "Failed to send message. Please try again.");
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  if (!groupId) {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-background/30 relative overflow-hidden">
        <div className="absolute inset-0 bg-grid-slate-100/50 [mask-image:linear-gradient(0deg,white,rgba(255,255,255,0.6))] -z-10 dark:bg-grid-slate-700/20" />

        <div className="flex flex-col items-center gap-4 p-8 text-center animate-in fade-in zoom-in-95 duration-500">
          <div className="relative">
            <div className="absolute inset-0 bg-primary/20 blur-3xl rounded-full" />
            <div className="relative bg-background/80 backdrop-blur-xl p-6 rounded-3xl shadow-lg border border-border/50 ring-1 ring-black/5">
              <MessageSquare className="h-12 w-12 text-primary" />
            </div>
          </div>

          <div className="space-y-2 max-w-sm">
            <h3 className="text-2xl font-bold tracking-tight">
              Welcome to ClassBuddy Chat
            </h3>
            <p className="text-muted-foreground">
              Select a group from the sidebar to start collaborating with your
              classmates and teachers.
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (!activeGroup || loading) {
    return (
      <div className="flex flex-col items-center justify-center h-full gap-3 text-muted-foreground bg-background/30">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
        <span className="text-sm font-medium">Loading group chat...</span>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full bg-background/30 relative overflow-hidden">
      <div className="absolute inset-0 bg-grid-slate-100/50 [mask-image:linear-gradient(0deg,white,rgba(255,255,255,0.6))] -z-10 dark:bg-grid-slate-700/20" />

      {/* Chat Header */}
      <div className="sticky top-0 z-10 flex items-center gap-4 p-4 border-b border-border/40 bg-background/80 backdrop-blur-md shadow-sm shrink-0">
        <Button
          variant="ghost"
          size="icon"
          className="md:hidden -ml-2"
          onClick={() => navigate("/chat-panel")}
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            width="24"
            height="24"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="m15 18-6-6 6-6" />
          </svg>
        </Button>
        <div className="relative">
          <Avatar className="h-10 w-10 border border-border shadow-sm">
            <AvatarImage
              src={activeGroup.image_url || activeGroup.owner?.image_url || ""}
              alt={activeGroup.group_name}
            />
            <AvatarFallback>
              {activeGroup.group_name.slice(0, 2).toUpperCase()}
            </AvatarFallback>
          </Avatar>
        </div>
        <div className="flex flex-col gap-0.5 flex-1">
          <span className="font-semibold tracking-tight">
            {activeGroup.group_name}
          </span>
          <span className="text-xs text-muted-foreground capitalize font-medium">
            {activeGroup.group_des || "Class Group"}
          </span>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground" aria-live="polite">
          <span
            className={`h-2 w-2 rounded-full ${
              wsStatus === "connected"
                ? "bg-emerald-500"
                : wsStatus === "connecting"
                  ? "bg-amber-500 animate-pulse"
                  : "bg-destructive"
            }`}
          />
          <span className="hidden sm:inline capitalize">{wsStatus}</span>
        </div>
      </div>

      {/* Message List */}
      <ScrollArea className="flex-1 p-4 min-h-0" ref={scrollRef}>
        <div className="flex flex-col gap-2 max-w-4xl mx-auto pb-4">
          {messageLoading && messages.length === 0 ? (
            <div className="text-center text-muted-foreground text-sm mt-10">
              Loading messages...
            </div>
          ) : (
            messages.map((msg) => {
              const isCurrentUser = Boolean(
                currentUserId &&
                  (msg.sender_id === currentUserId ||
                    msg.sender?.id === currentUserId ||
                    String(msg.sender_id) === String(currentUserId) ||
                    String(msg.sender?.id) === String(currentUserId) ||
                    (user?.email && msg.sender?.email && msg.sender.email === user.email))
              );

              return (
                <MessageBubble
                  key={msg.id}
                  message={{
                    id: msg.id,
                    content: msg.message,
                    timestamp: msg.created_at,
                    status: "read",
                    senderId: msg.sender_id,
                    receiverId: msg.group_id,
                  }}
                  isCurrentUser={isCurrentUser}
                  senderName={msg.sender?.full_name || "Unknown"}
                  senderAvatar={msg.sender?.image_url || ""}
                />
              );
            })
          )}
        </div>
      </ScrollArea>

      {/* Message Input */}
      <div className="p-4 bg-transparent">
        <div className="flex w-full items-end gap-2 max-w-4xl mx-auto bg-background/80 backdrop-blur-md p-2 rounded-3xl border border-black/30 shadow-lg ring-1 ring-black/5 dark:ring-white/10">
          <Textarea
            placeholder="Type your message..."
            className="min-h-[24px] max-h-[150px] py-3 bg-transparent border-0 focus-visible:ring-0 resize-none shadow-none"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <Button
            size="icon"
            aria-label="Send message"
            className="h-10 w-10 rounded-full bg-primary hover:bg-primary/90 shadow-md transition-all hover:scale-105 active:scale-95 mb-0.5"
            onClick={handleSendMessage}
            disabled={!inputValue.trim() || sendLoading}
          >
            {sendLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          </Button>
        </div>
      </div>
    </div>
  );
}
