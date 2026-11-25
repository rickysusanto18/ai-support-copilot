import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, sendChatStream } from "./chat";

function createSSEStream(events: string[]): ReadableStream<Uint8Array> {
    const encoder = new TextEncoder();

    return new ReadableStream({
        start(controller) {
            for (const event of events) {
                controller.enqueue(encoder.encode(event));
            }

            controller.close();
        },
    });
}

function mockStreamingResponse(
    events: string[],
    headers: Record<string, string> = {},
): Response {
    return new Response(createSSEStream(events), {
        status: 200,
        headers: {
            "Content-Type": "text/event-stream",
            "X-Request-ID": "test-request-123",
            ...headers,
        },
    });
}

afterEach(() => {
    vi.unstubAllGlobals();
});

describe("sendChatStream", () => {
    it("processes token events and returns the completed response", async () => {
        const response = mockStreamingResponse([
            'event: token\ndata: {"text":"Hello"}\n\n',
            'event: token\ndata: {"text":" world"}\n\n',
            'event: complete\ndata: {"answer":"Hello world","confidence":0.95,"citations":[{"chunk_id":3,"document_id":3}],"tools_used":[],"conversation_id":15,"request_id":"test-request-123"}\n\n',
        ]);

        const fetchMock = vi.fn().mockResolvedValue(response);
        vi.stubGlobal("fetch", fetchMock);

        const onToken = vi.fn();

        const result = await sendChatStream(
            "Hello?",
            undefined,
            { onToken },
        );

        expect(fetchMock).toHaveBeenCalledOnce();

        expect(onToken).toHaveBeenNthCalledWith(1, "Hello");
        expect(onToken).toHaveBeenNthCalledWith(2, " world");

        expect(result.data).toEqual({
            answer: "Hello world",
            confidence: 0.95,
            citations: [{ chunk_id: 3, document_id: 3 }],
            tools_used: [],
            conversation_id: 15,
        });

        expect(result.requestID).toBe("test-request-123");
    });

    it("handles a fallback event", async () => {
        const response = mockStreamingResponse([
            'event: fallback\ndata: {"answer":"I do not have enough information.","reason":"no_relevant_context","conversation_id":20,"request_id":"fallback-request"}\n\n',
        ]);

        vi.stubGlobal(
            "fetch",
            vi.fn().mockResolvedValue(response),
        );

        const onToken = vi.fn();

        const result = await sendChatStream(
            "What is the weather on Mars?",
            undefined,
            { onToken },
        );

        expect(onToken).toHaveBeenCalledWith(
            "I do not have enough information.",
        );

        expect(result.data).toEqual({
            answer: "I do not have enough information.",
            confidence: 0,
            citations: [],
            tools_used: [],
            conversation_id: 20,
        });

        expect(result.requestID).toBe("fallback-request");
    });

    it("throws ApiError when the server sends an error event", async () => {
        const response = mockStreamingResponse([
            'event: error\ndata: {"message":"An unexpected streaming error occurred.","request_id":"error-request"}\n\n',
        ]);

        vi.stubGlobal(
            "fetch",
            vi.fn().mockResolvedValue(response),
        );

        const onToken = vi.fn();

        await expect(
            sendChatStream(
                "Please help me",
                undefined,
                { onToken },
            ),
        ).rejects.toMatchObject({
            name: "ApiError",
            message: "An unexpected streaming error occurred.",
            requestID: "error-request",
        });

        expect(onToken).not.toHaveBeenCalled();
    });

    it("throws ApiError when the HTTP request fails", async () => {
        const response = new Response(
            JSON.stringify({ detail: "Internal server error" }),
            {
                status: 500,
                headers: {
                    "Content-Type": "application/json",
                    "X-Request-ID": "http-error-123",
                },
            },
        );

        vi.stubGlobal(
            "fetch",
            vi.fn().mockResolvedValue(response),
        );

        await expect(
            sendChatStream(
                "Please help me",
                undefined,
                { onToken: vi.fn() },
            ),
        ).rejects.toBeInstanceOf(ApiError);
    });
});
