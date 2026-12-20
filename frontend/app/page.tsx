"use client";

import { useCallback, useEffect, useState } from "react";
import { createClient } from "genlayer-js";
import { studionet } from "genlayer-js/chains";

const CONTRACT =
  process.env.NEXT_PUBLIC_CONTRACT_ADDRESS ||
  "0xc041E0D80e4754dd9e43778e50A4E36A14A5C854";

type LeaderboardRow = {
  player: string;
  points: number;
  exact_scores: number;
  best_streak: number;
};

function readClient() {
  return createClient({ chain: studionet });
}

function writeClient(address: string) {
  return createClient({
    chain: studionet,
    account: address as `0x${string}`,
  } as any);
}

const card: React.CSSProperties = {
  background: "#141b33",
  border: "1px solid #26315c",
  borderRadius: 12,
  padding: 20,
  marginBottom: 20,
};
const input: React.CSSProperties = {
  background: "#0b1020",
  border: "1px solid #26315c",
  borderRadius: 8,
  color: "#e8ecf8",
  padding: "8px 10px",
  marginRight: 8,
  marginBottom: 8,
};
const button: React.CSSProperties = {
  background: "#4f6df5",
  border: "none",
  borderRadius: 8,
  color: "white",
  padding: "9px 16px",
  cursor: "pointer",
  fontWeight: 600,
};

export default function Home() {
  const [board, setBoard] = useState<LeaderboardRow[]>([]);
  const [account, setAccount] = useState<string>("");
  const [status, setStatus] = useState<string>("");
  const [date, setDate] = useState("");
  const [home, setHome] = useState("");
  const [away, setAway] = useState("");
  const [homeGoals, setHomeGoals] = useState(1);
  const [awayGoals, setAwayGoals] = useState(0);
  const [predictionId, setPredictionId] = useState("");

  const refresh = useCallback(async () => {
    try {
      const rows: any = await readClient().readContract({
        address: CONTRACT as `0x${string}`,
        functionName: "get_leaderboard",
        args: [],
      });
      setBoard(Array.isArray(rows) ? rows : []);
    } catch (e: any) {
      setStatus(`Could not load leaderboard: ${e?.message || e}`);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  async function connect() {
    const eth = (window as any).ethereum;
    if (!eth) {
      setStatus("No EVM wallet found. Install MetaMask to play.");
      return;
    }
    try {
      const accounts = await eth.request({ method: "eth_requestAccounts" });
      try {
        await eth.request({
          method: "wallet_switchEthereumChain",
          params: [{ chainId: "0xF22F" }], // 61999
        });
      } catch (err: any) {
        if (err?.code === 4902) {
          await eth.request({
            method: "wallet_addEthereumChain",
            params: [
              {
                chainId: "0xF22F",
                chainName: "GenLayer Studio",
                nativeCurrency: { name: "GEN", symbol: "GEN", decimals: 18 },
                rpcUrls: ["https://studio.genlayer.com/api"],
                blockExplorerUrls: ["https://explorer-studio.genlayer.com"],
              },
            ],
          });
        }
      }
      setAccount(accounts[0]);
      setStatus(`Connected: ${accounts[0]}`);
    } catch (e: any) {
      setStatus(`Connect failed: ${e?.message || e}`);
    }
  }

  async function send(functionName: string, args: any[], label: string) {
    if (!account) {
      setStatus("Connect your wallet first.");
      return;
    }
    try {
      setStatus(`${label} submitted, waiting for consensus…`);
      const client = writeClient(account);
      const hash = await client.writeContract({
        address: CONTRACT as `0x${string}`,
        functionName,
        args,
        value: BigInt(0),
      } as any);
      await client.waitForTransactionReceipt({ hash, retries: 200 } as any);
      setStatus(`${label} accepted. Tx: ${hash}`);
      await refresh();
    } catch (e: any) {
      setStatus(`${label} failed: ${e?.message || e}`);
    }
  }

  return (
    <main style={{ maxWidth: 860, margin: "0 auto", padding: "40px 20px" }}>
      <h1 style={{ fontSize: 40, marginBottom: 4 }}>⚽ ScoreCast</h1>
      <p style={{ color: "#a9b4d8", lineHeight: 1.6 }}>
        Predict the <strong>exact final score</strong> of football matches and
        earn tiered points — exact score 10, correct goal difference 6,
        correct winner 3, plus streak bonuses. Results are settled
        trustlessly: the GenLayer contract reads the real result from BBC
        Sport and validators agree on the score through the equivalence
        principle. No trusted oracle decides who was right.
      </p>
      <p style={{ color: "#7d89b3", fontSize: 14 }}>
        Contract (GenLayer Studio, chain 61999): {CONTRACT}
      </p>

      <div style={card}>
        <h2 style={{ marginTop: 0 }}>🏆 All-time leaderboard</h2>
        {board.length === 0 ? (
          <p style={{ color: "#a9b4d8" }}>No resolved predictions yet — be the first.</p>
        ) : (
          <table style={{ width: "100%", borderCollapse: "collapse" }}>
            <thead>
              <tr style={{ textAlign: "left", color: "#7d89b3" }}>
                <th style={{ padding: 6 }}>#</th>
                <th>Player</th>
                <th>Points</th>
                <th>Exact scores</th>
                <th>Best streak</th>
              </tr>
            </thead>
            <tbody>
              {board.map((row, i) => (
                <tr key={row.player} style={{ borderTop: "1px solid #26315c" }}>
                  <td style={{ padding: 6 }}>{i + 1}</td>
                  <td style={{ fontFamily: "monospace", fontSize: 13 }}>{row.player}</td>
                  <td>{String(row.points)}</td>
                  <td>{String(row.exact_scores)}</td>
                  <td>{String(row.best_streak)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <button style={{ ...button, marginTop: 12 }} onClick={refresh}>
          Refresh
        </button>
      </div>

      <div style={card}>
        <h2 style={{ marginTop: 0 }}>🎯 Make a prediction</h2>
        {!account && (
          <button style={button} onClick={connect}>
            Connect wallet (GenLayer Studio)
          </button>
        )}
        <div style={{ marginTop: 12 }}>
          <input style={input} type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          <input style={input} placeholder="Home team" value={home} onChange={(e) => setHome(e.target.value)} />
          <input style={input} placeholder="Away team" value={away} onChange={(e) => setAway(e.target.value)} />
          <input
            style={{ ...input, width: 70 }}
            type="number"
            min={0}
            max={20}
            value={homeGoals}
            onChange={(e) => setHomeGoals(Number(e.target.value))}
          />
          <span style={{ marginRight: 8 }}>–</span>
          <input
            style={{ ...input, width: 70 }}
            type="number"
            min={0}
            max={20}
            value={awayGoals}
            onChange={(e) => setAwayGoals(Number(e.target.value))}
          />
        </div>
        <button
          style={button}
          onClick={() =>
            send("predict", [date, home, away, homeGoals, awayGoals], "Prediction")
          }
        >
          Submit prediction
        </button>
        <p style={{ color: "#7d89b3", fontSize: 13 }}>
          Your prediction id is <code>YYYY-MM-DD:home vs away</code> (lowercase).
        </p>
      </div>

      <div style={card}>
        <h2 style={{ marginTop: 0 }}>✅ Resolve after full time</h2>
        <input
          style={{ ...input, width: "70%" }}
          placeholder="2024-06-20:spain vs italy"
          value={predictionId}
          onChange={(e) => setPredictionId(e.target.value)}
        />
        <button style={button} onClick={() => send("resolve", [predictionId], "Resolve")}>
          Resolve prediction
        </button>
        <p style={{ color: "#7d89b3", fontSize: 13 }}>
          The contract fetches the BBC Sport result and validators reach
          consensus on the final score before points are awarded.
        </p>
      </div>

      {status && (
        <p style={{ background: "#141b33", border: "1px solid #26315c", borderRadius: 8, padding: 12, wordBreak: "break-all" }}>
          {status}
        </p>
      )}
    </main>
  );
}
