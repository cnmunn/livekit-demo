export type SessionEvent =
  | {
      type: "user_transcript";
      version: number;
      turnId: string;
      text: string;
    }
  | {
      type: "tool_call";
      version: number;
      turnId: string;
      name: string;
      args: Record<string, unknown>;
    }
  | {
      type: "tool_result";
      version: number;
      turnId: string;
      name: string;
      result: Record<string, unknown>;
    }
  | {
      type: "agent_response";
      version: number;
      turnId: string;
      text: string;
    }
  | {
      type: "error";
      version: number;
      scope: "stt" | "llm" | "tts" | "tool" | "session";
      message: string;
    };
