// Student chat page — orchestrates session lifecycle, messages, polling
'use client';

import { useParams, useRouter } from 'next/navigation';
import { useCallback, useEffect, useRef, useState } from 'react';
import ChatCompletionBanner from '@/components/chat/ChatCompletionBanner';
import ChatEscalationBanner from '@/components/chat/ChatEscalationBanner';
import ChatHeader from '@/components/chat/ChatHeader';
import ChatInput from '@/components/chat/ChatInput';
import ErrorToast from '@/components/chat/ErrorToast';
import MessageBubble, { ChatMessage } from '@/components/chat/MessageBubble';
import TypingIndicator from '@/components/chat/TypingIndicator';
import { api, ApiError } from '@/lib/api';
import { clearAuth, getRole, isAuthenticated } from '@/lib/auth';

type Status = 'loading' | 'active' | 'completed' | 'escalated';

interface ChatExerciseInfo {
  id: number;
  content_text: string;
  exercise_type: string;
  difficulty: number;
}

interface ChatStartResponse {
  session_id: number;
  exercise: ChatExerciseInfo;
  messages: ChatMessage[];
  welcome_message: string;
  current_step: number;
  total_steps: number;
  current_hint_level: number;
  status: string;
}

interface ChatMessageResult {
  bot_message: string;
  hint_level_used: number;
  current_step: number;
  total_steps: number;
  current_hint_level: number;
  is_correct: boolean | null;
  is_completed: boolean;
  is_escalated: boolean;
}

export default function StudentChatPage() {
  const router = useRouter();
  const params = useParams();
  const exerciseId = Number(params?.exerciseId);

  const [sessionId, setSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [exercise, setExercise] = useState<ChatExerciseInfo | null>(null);
  const [currentStep, setCurrentStep] = useState(1);
  const [totalSteps, setTotalSteps] = useState(1);
  const [currentHintLevel, setCurrentHintLevel] = useState(0);
  const [status, setStatus] = useState<Status>('loading');
  const [inputText, setInputText] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [isHeaderExpanded, setIsHeaderExpanded] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [rateLimitUntil, setRateLimitUntil] = useState<number>(0);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const messagesContainerRef = useRef<HTMLDivElement>(null);
  const stickToBottomRef = useRef(true);
  const tempIdRef = useRef(0);

  const scrollToBottom = useCallback((smooth = true) => {
    messagesEndRef.current?.scrollIntoView({
      behavior: smooth ? 'smooth' : 'auto',
    });
  }, []);

  // Detect if user scrolled up — disable auto-scroll
  const handleScroll = useCallback(() => {
    const c = messagesContainerRef.current;
    if (!c) return;
    const distanceFromBottom =
      c.scrollHeight - c.scrollTop - c.clientHeight;
    stickToBottomRef.current = distanceFromBottom < 100;
  }, []);

  // Start session on mount
  useEffect(() => {
    if (!isAuthenticated() || getRole() !== 'student') {
      router.replace('/student/join');
      return;
    }
    if (!exerciseId) return;

    (async () => {
      try {
        const res = await api.post<ChatStartResponse>(
          '/api/student/chat/start',
          { exercise_id: exerciseId }
        );
        setSessionId(res.session_id);
        setExercise(res.exercise);
        setMessages(res.messages);
        setCurrentStep(res.current_step);
        setTotalSteps(res.total_steps);
        setCurrentHintLevel(res.current_hint_level);
        setStatus(res.status as Status);
        setTimeout(() => scrollToBottom(false), 50);
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          clearAuth();
          router.replace('/student/join');
          return;
        }
        setError(
          err instanceof ApiError ? err.detail : 'Không tải được bài'
        );
        setStatus('active'); // allow retry UI
      }
    })();
  }, [exerciseId, router, scrollToBottom]);

  // Auto-scroll when messages change (if user is stuck to bottom)
  useEffect(() => {
    if (stickToBottomRef.current) {
      scrollToBottom(true);
    }
  }, [messages, isSending, scrollToBottom]);

  const sendMessage = useCallback(
    async (text: string) => {
      if (!sessionId || isSending) return;
      if (Date.now() < rateLimitUntil) return;

      setIsSending(true);
      setError(null);

      // Optimistic student bubble
      tempIdRef.current -= 1;
      const tempId = tempIdRef.current;
      const optimistic: ChatMessage = {
        id: tempId,
        role: 'student',
        content_text: text,
        hint_level_used: null,
        step_reference: currentStep,
        created_at: new Date().toISOString(),
        pending: true,
      };
      setMessages((prev) => [...prev, optimistic]);
      stickToBottomRef.current = true;

      try {
        const res = await api.post<ChatMessageResult>(
          `/api/student/chat/${sessionId}/message`,
          { message_text: text }
        );
        // Mark student as delivered + append bot
        setMessages((prev) => [
          ...prev.map((m) =>
            m.id === tempId ? { ...m, pending: false } : m
          ),
          {
            id: `bot-${Date.now()}`,
            role: 'bot',
            content_text: res.bot_message,
            hint_level_used: res.hint_level_used || null,
            step_reference: res.current_step,
            created_at: new Date().toISOString(),
          },
        ]);
        setCurrentStep(res.current_step);
        setTotalSteps(res.total_steps);
        setCurrentHintLevel(res.current_hint_level);
        if (res.is_completed) setStatus('completed');
        else if (res.is_escalated) setStatus('escalated');
      } catch (err) {
        // Mark optimistic as failed
        setMessages((prev) =>
          prev.map((m) =>
            m.id === tempId ? { ...m, pending: false, failed: true } : m
          )
        );
        if (err instanceof ApiError) {
          if (err.status === 429) {
            setError('Gửi quá nhiều tin nhắn, đợi chút nhé');
            setRateLimitUntil(Date.now() + 30_000);
          } else if (err.status === 400) {
            setError(err.detail);
          } else if (err.status === 401) {
            clearAuth();
            router.replace('/student/join');
            return;
          } else {
            setError('Có lỗi xảy ra, thử lại nhé');
          }
        } else {
          setError('Mất kết nối, thử lại');
        }
      } finally {
        setIsSending(false);
      }
    },
    [sessionId, isSending, currentStep, rateLimitUntil, router]
  );

  function handleSend() {
    const text = inputText.trim();
    if (!text) return;
    setInputText('');
    sendMessage(text);
  }

  function handleRetry() {
    // Retry last failed student message
    const lastFailed = [...messages].reverse().find((m) => m.failed);
    if (lastFailed) {
      setMessages((prev) => prev.filter((m) => m.id !== lastFailed.id));
      sendMessage(lastFailed.content_text);
    }
    setError(null);
  }

  function handleBack() {
    router.back();
  }

  const inputDisabled =
    status !== 'active' || Date.now() < rateLimitUntil;

  return (
    <main className="h-[100dvh] flex flex-col bg-white max-w-2xl mx-auto">
      {exercise && (
        <ChatHeader
          contentText={exercise.content_text}
          currentStep={currentStep}
          totalSteps={totalSteps}
          currentHintLevel={currentHintLevel}
          isExpanded={isHeaderExpanded}
          onToggle={() => setIsHeaderExpanded((v) => !v)}
          onBack={handleBack}
        />
      )}

      <div
        ref={messagesContainerRef}
        onScroll={handleScroll}
        role="log"
        aria-live="polite"
        className="flex-1 overflow-y-auto px-3 py-4 space-y-3"
      >
        {status === 'loading' && (
          <p className="text-center text-sm text-slate-500">Đang tải...</p>
        )}
        {messages.map((m) => (
          <MessageBubble key={m.id} message={m} />
        ))}
        <TypingIndicator visible={isSending} />
        <div ref={messagesEndRef} />
      </div>

      {error && (
        <ErrorToast
          message={error}
          onRetry={
            messages.some((m) => m.failed) ? handleRetry : undefined
          }
          onDismiss={() => setError(null)}
        />
      )}

      {status === 'completed' ? (
        <ChatCompletionBanner onContinue={handleBack} />
      ) : status === 'escalated' ? (
        <ChatEscalationBanner onBack={handleBack} />
      ) : (
        <ChatInput
          value={inputText}
          onChange={setInputText}
          onSend={handleSend}
          disabled={inputDisabled}
          isSending={isSending}
        />
      )}
    </main>
  );
}
