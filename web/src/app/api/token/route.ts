import { AccessToken, AgentDispatchClient, RoomServiceClient } from "livekit-server-sdk";
import { z } from "zod";

const bodySchema = z.object({
  roomName: z.string().min(1),
  participantName: z.string().min(1),
});

function serviceUrlFromLiveKitUrl(url: string) {
  if (url.startsWith("wss://")) {
    return url.replace("wss://", "https://");
  }

  if (url.startsWith("ws://")) {
    return url.replace("ws://", "http://");
  }

  return url;
}

export async function POST(request: Request) {
  const json = await request.json();
  const body = bodySchema.parse(json);
  const roomPrefix = process.env.LIVEKIT_ROOM_PREFIX ?? "acme-support";

  if (!body.roomName.startsWith(roomPrefix)) {
    return Response.json({ error: "Invalid room name." }, { status: 400 });
  }

  const apiKey = process.env.LIVEKIT_API_KEY;
  const apiSecret = process.env.LIVEKIT_API_SECRET;
  const livekitUrl = process.env.NEXT_PUBLIC_LIVEKIT_URL;
  if (!apiKey || !apiSecret || !livekitUrl) {
    return Response.json({ error: "Missing LiveKit server credentials." }, { status: 500 });
  }

  const serviceUrl = serviceUrlFromLiveKitUrl(livekitUrl);
  const roomService = new RoomServiceClient(serviceUrl, apiKey, apiSecret);
  const dispatchClient = new AgentDispatchClient(serviceUrl, apiKey, apiSecret);
  const agentName = process.env.LIVEKIT_AGENT_NAME ?? "acme-voice-agent";

  const rooms = await roomService.listRooms([body.roomName]);
  if (rooms.length === 0) {
    await roomService.createRoom({
      name: body.roomName,
      emptyTimeout: 60,
      departureTimeout: 15,
    });
  }

  const existingDispatches = await dispatchClient.listDispatch(body.roomName);
  const alreadyDispatched = existingDispatches.some((dispatch) => dispatch.agentName === agentName);

  if (!alreadyDispatched) {
    await dispatchClient.createDispatch(body.roomName, agentName, {
      metadata: JSON.stringify({
        requestedBy: body.participantName,
      }),
    });
  }

  const token = new AccessToken(apiKey, apiSecret, {
    identity: body.participantName,
    ttl: "15m",
  });

  token.addGrant({
    roomJoin: true,
    room: body.roomName,
    canPublish: true,
    canSubscribe: true,
    canPublishData: true,
  });

  return Response.json({ token: await token.toJwt() });
}
