/**
 * Program IDL in camelCase format in order to be used in JS/TS.
 *
 * Note that this is only a type helper and is not the actual IDL. The original
 * IDL can be found at `target/idl/heatwave.json`.
 */
export type Heatwave = {
  "address": "Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS",
  "metadata": {
    "name": "heatwave",
    "version": "0.1.0",
    "spec": "0.1.0",
    "description": "Heatwave vault / market stub (Anchor)"
  },
  "instructions": [
    {
      "name": "closePosition",
      "docs": [
        "Close a position. Settles PnL vs current `OraclePrice` and returns collateral ± PnL."
      ],
      "discriminator": [
        123,
        134,
        81,
        0,
        49,
        68,
        98,
        98
      ],
      "accounts": [
        {
          "name": "owner",
          "signer": true
        },
        {
          "name": "perp",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  101,
                  114,
                  112
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          },
          "relations": [
            "position"
          ]
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "market",
          "relations": [
            "perp"
          ]
        },
        {
          "name": "oracle",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "position",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  115,
                  105,
                  116,
                  105,
                  111,
                  110
                ]
              },
              {
                "kind": "account",
                "path": "perp"
              },
              {
                "kind": "account",
                "path": "position.owner",
                "account": "positionState"
              },
              {
                "kind": "account",
                "path": "position.nonce",
                "account": "positionState"
              }
            ]
          }
        },
        {
          "name": "ownerCollateral",
          "writable": true
        },
        {
          "name": "collateralVault",
          "writable": true
        },
        {
          "name": "tokenProgram",
          "address": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        }
      ],
      "args": []
    },
    {
      "name": "initializeMarket",
      "docs": [
        "Creates [`MarketConfig`] PDA under seeds `[b\"market\", symbol_hash]`."
      ],
      "discriminator": [
        35,
        35,
        189,
        193,
        155,
        48,
        170,
        203
      ],
      "accounts": [
        {
          "name": "authority",
          "writable": true,
          "signer": true
        },
        {
          "name": "marketConfig",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "arg",
                "path": "symbolHash"
              }
            ]
          }
        },
        {
          "name": "systemProgram",
          "address": "11111111111111111111111111111111"
        }
      ],
      "args": [
        {
          "name": "symbolHash",
          "type": {
            "array": [
              "u8",
              32
            ]
          }
        }
      ]
    },
    {
      "name": "initializeOracle",
      "docs": [
        "Creates [`OraclePrice`] PDA under `[b\"oracle\", market_config.key()]`. Authority-gated."
      ],
      "discriminator": [
        144,
        223,
        131,
        120,
        196,
        253,
        181,
        99
      ],
      "accounts": [
        {
          "name": "authority",
          "writable": true,
          "signer": true
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "oracle",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "systemProgram",
          "address": "11111111111111111111111111111111"
        }
      ],
      "args": [
        {
          "name": "publisher",
          "type": "pubkey"
        }
      ]
    },
    {
      "name": "initializePerp",
      "docs": [
        "Wire collateral mint + vault token account into a perp market. One-time per market."
      ],
      "discriminator": [
        55,
        5,
        132,
        139,
        86,
        4,
        68,
        236
      ],
      "accounts": [
        {
          "name": "authority",
          "writable": true,
          "signer": true
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "perp",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  101,
                  114,
                  112
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "collateralMint"
        },
        {
          "name": "collateralVault"
        },
        {
          "name": "systemProgram",
          "address": "11111111111111111111111111111111"
        }
      ],
      "args": [
        {
          "name": "maxLeverageBps",
          "type": "u16"
        },
        {
          "name": "maxOpenInterest",
          "type": "u64"
        }
      ]
    },
    {
      "name": "initializeVault",
      "docs": [
        "Creates [`VaultState`] PDA under `[b\"vault\", market_config.key()]`."
      ],
      "discriminator": [
        48,
        191,
        163,
        44,
        71,
        129,
        63,
        164
      ],
      "accounts": [
        {
          "name": "payer",
          "writable": true,
          "signer": true
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "vault",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  118,
                  97,
                  117,
                  108,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "systemProgram",
          "address": "11111111111111111111111111111111"
        }
      ],
      "args": []
    },
    {
      "name": "liquidatePosition",
      "docs": [
        "Liquidate a position whose remaining margin <= 10%. Anyone may call."
      ],
      "discriminator": [
        187,
        74,
        229,
        149,
        102,
        81,
        221,
        68
      ],
      "accounts": [
        {
          "name": "liquidator",
          "signer": true
        },
        {
          "name": "perp",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  101,
                  114,
                  112
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          },
          "relations": [
            "position"
          ]
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "market",
          "relations": [
            "perp"
          ]
        },
        {
          "name": "oracle",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "position",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  115,
                  105,
                  116,
                  105,
                  111,
                  110
                ]
              },
              {
                "kind": "account",
                "path": "perp"
              },
              {
                "kind": "account",
                "path": "position.owner",
                "account": "positionState"
              },
              {
                "kind": "account",
                "path": "position.nonce",
                "account": "positionState"
              }
            ]
          }
        }
      ],
      "args": []
    },
    {
      "name": "openPosition",
      "docs": [
        "Open a leveraged position by depositing collateral. Reads `OraclePrice.mark_price_micro_usd`."
      ],
      "discriminator": [
        135,
        128,
        47,
        77,
        15,
        152,
        240,
        49
      ],
      "accounts": [
        {
          "name": "owner",
          "writable": true,
          "signer": true
        },
        {
          "name": "perp",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  101,
                  114,
                  112
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "market",
          "relations": [
            "perp"
          ]
        },
        {
          "name": "oracle",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "position",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  112,
                  111,
                  115,
                  105,
                  116,
                  105,
                  111,
                  110
                ]
              },
              {
                "kind": "account",
                "path": "perp"
              },
              {
                "kind": "account",
                "path": "owner"
              },
              {
                "kind": "arg",
                "path": "nonce"
              }
            ]
          }
        },
        {
          "name": "ownerCollateral",
          "writable": true
        },
        {
          "name": "collateralVault",
          "writable": true
        },
        {
          "name": "tokenProgram",
          "address": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        },
        {
          "name": "systemProgram",
          "address": "11111111111111111111111111111111"
        }
      ],
      "args": [
        {
          "name": "side",
          "type": {
            "defined": {
              "name": "positionSide"
            }
          }
        },
        {
          "name": "margin",
          "type": "u64"
        },
        {
          "name": "leverageBps",
          "type": "u16"
        },
        {
          "name": "nonce",
          "type": "u64"
        }
      ]
    },
    {
      "name": "publishOraclePrice",
      "docs": [
        "Single-publisher V1 oracle update. Signer must equal `oracle.publisher`."
      ],
      "discriminator": [
        6,
        122,
        34,
        213,
        77,
        252,
        10,
        83
      ],
      "accounts": [
        {
          "name": "publisher",
          "signer": true
        },
        {
          "name": "oracle",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "market",
          "relations": [
            "oracle"
          ]
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        }
      ],
      "args": [
        {
          "name": "fairPriceMicroUsd",
          "type": "u64"
        },
        {
          "name": "markPriceMicroUsd",
          "type": "u64"
        },
        {
          "name": "confidenceBps",
          "type": "u16"
        },
        {
          "name": "levelScoreBps",
          "type": "u16"
        },
        {
          "name": "momentumScoreBps",
          "type": "u16"
        },
        {
          "name": "normalizedPopularityBps",
          "type": "u16"
        },
        {
          "name": "followersTotal",
          "type": "u64"
        },
        {
          "name": "engagement1h",
          "type": "u64"
        },
        {
          "name": "platformsLive",
          "type": "u8"
        },
        {
          "name": "unixTs",
          "type": "i64"
        }
      ]
    },
    {
      "name": "setOraclePublisher",
      "docs": [
        "Rotate the publisher keypair. Only the market authority may call this."
      ],
      "discriminator": [
        76,
        10,
        52,
        206,
        202,
        118,
        209,
        53
      ],
      "accounts": [
        {
          "name": "authority",
          "signer": true
        },
        {
          "name": "marketConfig",
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  109,
                  97,
                  114,
                  107,
                  101,
                  116
                ]
              },
              {
                "kind": "account",
                "path": "market_config.symbol_hash",
                "account": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "oracle",
          "writable": true,
          "pda": {
            "seeds": [
              {
                "kind": "const",
                "value": [
                  111,
                  114,
                  97,
                  99,
                  108,
                  101
                ]
              },
              {
                "kind": "account",
                "path": "marketConfig"
              }
            ]
          }
        },
        {
          "name": "market",
          "relations": [
            "oracle"
          ]
        }
      ],
      "args": [
        {
          "name": "newPublisher",
          "type": "pubkey"
        }
      ]
    }
  ],
  "accounts": [
    {
      "name": "marketConfig",
      "discriminator": [
        119,
        255,
        200,
        88,
        252,
        82,
        128,
        24
      ]
    },
    {
      "name": "oraclePrice",
      "discriminator": [
        71,
        166,
        229,
        21,
        54,
        247,
        8,
        34
      ]
    },
    {
      "name": "perpMarket",
      "discriminator": [
        10,
        223,
        12,
        44,
        107,
        245,
        55,
        247
      ]
    },
    {
      "name": "positionState",
      "discriminator": [
        154,
        47,
        151,
        70,
        8,
        128,
        206,
        231
      ]
    },
    {
      "name": "vaultState",
      "discriminator": [
        228,
        196,
        82,
        165,
        98,
        210,
        235,
        152
      ]
    }
  ],
  "events": [
    {
      "name": "oraclePricePublished",
      "discriminator": [
        24,
        195,
        181,
        165,
        98,
        133,
        123,
        75
      ]
    },
    {
      "name": "positionClosed",
      "discriminator": [
        157,
        163,
        227,
        228,
        13,
        97,
        138,
        121
      ]
    },
    {
      "name": "positionLiquidated",
      "discriminator": [
        40,
        107,
        90,
        214,
        96,
        30,
        61,
        128
      ]
    },
    {
      "name": "positionOpened",
      "discriminator": [
        237,
        175,
        243,
        230,
        147,
        117,
        101,
        121
      ]
    }
  ],
  "errors": [
    {
      "code": 6000,
      "name": "invalidLeverage",
      "msg": "Invalid leverage"
    },
    {
      "code": 6001,
      "name": "invalidMargin",
      "msg": "Margin must be greater than zero"
    },
    {
      "code": 6002,
      "name": "oracleNotInitialized",
      "msg": "Oracle has not been initialized with a published price"
    },
    {
      "code": 6003,
      "name": "staleOracle",
      "msg": "Oracle price is too stale"
    },
    {
      "code": 6004,
      "name": "positionNotOpen",
      "msg": "Position is not open"
    },
    {
      "code": 6005,
      "name": "notLiquidatable",
      "msg": "Position is not eligible for liquidation"
    },
    {
      "code": 6006,
      "name": "openInterestCap",
      "msg": "Open interest cap reached"
    },
    {
      "code": 6007,
      "name": "overflow",
      "msg": "Arithmetic overflow"
    },
    {
      "code": 6008,
      "name": "unauthorized",
      "msg": "Caller is not the position owner"
    },
    {
      "code": 6009,
      "name": "invalidCollateralVault",
      "msg": "Collateral vault must be owned by perp PDA"
    },
    {
      "code": 6010,
      "name": "invalidCollateralAccount",
      "msg": "Collateral token account mismatch"
    }
  ],
  "types": [
    {
      "name": "marketConfig",
      "docs": [
        "Canonical routing key for a market; hash UTF-8 symbol off-chain (e.g. SHA-256 / BLAKE3)."
      ],
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "authority",
            "type": "pubkey"
          },
          {
            "name": "symbolHash",
            "type": {
              "array": [
                "u8",
                32
              ]
            }
          },
          {
            "name": "bump",
            "type": "u8"
          }
        ]
      }
    },
    {
      "name": "oraclePrice",
      "docs": [
        "Single-publisher Heatwave social oracle account.",
        "",
        "All `*_bps` fields are basis points scaled to 10_000 (so a popularity score of 73.5 = 7_350).",
        "Prices use micro-USD (1 USD = 1_000_000) so we can store sub-cent precision in a u64."
      ],
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "publisher",
            "type": "pubkey"
          },
          {
            "name": "fairPriceMicroUsd",
            "type": "u64"
          },
          {
            "name": "markPriceMicroUsd",
            "type": "u64"
          },
          {
            "name": "confidenceBps",
            "type": "u16"
          },
          {
            "name": "levelScoreBps",
            "type": "u16"
          },
          {
            "name": "momentumScoreBps",
            "type": "u16"
          },
          {
            "name": "normalizedPopularityBps",
            "type": "u16"
          },
          {
            "name": "followersTotal",
            "type": "u64"
          },
          {
            "name": "engagement1h",
            "type": "u64"
          },
          {
            "name": "platformsLive",
            "type": "u8"
          },
          {
            "name": "publishedSlot",
            "type": "u64"
          },
          {
            "name": "publishedUnixTs",
            "type": "i64"
          },
          {
            "name": "bump",
            "type": "u8"
          }
        ]
      }
    },
    {
      "name": "oraclePricePublished",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "fairPriceMicroUsd",
            "type": "u64"
          },
          {
            "name": "markPriceMicroUsd",
            "type": "u64"
          },
          {
            "name": "confidenceBps",
            "type": "u16"
          },
          {
            "name": "slot",
            "type": "u64"
          },
          {
            "name": "unixTs",
            "type": "i64"
          }
        ]
      }
    },
    {
      "name": "perpMarket",
      "docs": [
        "Per-market perp config. PDA seeds `[b\"perp\", market_config]`."
      ],
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "collateralMint",
            "type": "pubkey"
          },
          {
            "name": "collateralVault",
            "type": "pubkey"
          },
          {
            "name": "maxLeverageBps",
            "type": "u16"
          },
          {
            "name": "maxOpenInterest",
            "type": "u64"
          },
          {
            "name": "longOpenInterest",
            "type": "u64"
          },
          {
            "name": "shortOpenInterest",
            "type": "u64"
          },
          {
            "name": "positionCount",
            "type": "u64"
          },
          {
            "name": "bump",
            "type": "u8"
          }
        ]
      }
    },
    {
      "name": "positionClosed",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "owner",
            "type": "pubkey"
          },
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "payout",
            "type": "u64"
          },
          {
            "name": "exitPriceMicroUsd",
            "type": "u64"
          }
        ]
      }
    },
    {
      "name": "positionLiquidated",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "owner",
            "type": "pubkey"
          },
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "residual",
            "type": "u64"
          }
        ]
      }
    },
    {
      "name": "positionOpened",
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "owner",
            "type": "pubkey"
          },
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "side",
            "type": "u8"
          },
          {
            "name": "margin",
            "type": "u64"
          },
          {
            "name": "leverageBps",
            "type": "u16"
          },
          {
            "name": "notional",
            "type": "u64"
          },
          {
            "name": "entryPriceMicroUsd",
            "type": "u64"
          }
        ]
      }
    },
    {
      "name": "positionSide",
      "type": {
        "kind": "enum",
        "variants": [
          {
            "name": "long"
          },
          {
            "name": "short"
          }
        ]
      }
    },
    {
      "name": "positionState",
      "docs": [
        "Per-user position. PDA seeds `[b\"position\", perp, owner, nonce]`."
      ],
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "owner",
            "type": "pubkey"
          },
          {
            "name": "perp",
            "type": "pubkey"
          },
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "side",
            "type": {
              "defined": {
                "name": "positionSide"
              }
            }
          },
          {
            "name": "status",
            "type": {
              "defined": {
                "name": "positionStatus"
              }
            }
          },
          {
            "name": "margin",
            "type": "u64"
          },
          {
            "name": "leverageBps",
            "type": "u16"
          },
          {
            "name": "notional",
            "type": "u64"
          },
          {
            "name": "entryPriceMicroUsd",
            "type": "u64"
          },
          {
            "name": "openedSlot",
            "type": "u64"
          },
          {
            "name": "openedUnixTs",
            "type": "i64"
          },
          {
            "name": "nonce",
            "type": "u64"
          },
          {
            "name": "bump",
            "type": "u8"
          }
        ]
      }
    },
    {
      "name": "positionStatus",
      "type": {
        "kind": "enum",
        "variants": [
          {
            "name": "open"
          },
          {
            "name": "closed"
          },
          {
            "name": "liquidated"
          }
        ]
      }
    },
    {
      "name": "vaultState",
      "docs": [
        "Vault bookkeeping stub."
      ],
      "type": {
        "kind": "struct",
        "fields": [
          {
            "name": "market",
            "type": "pubkey"
          },
          {
            "name": "tvlLamports",
            "type": "u64"
          },
          {
            "name": "bump",
            "type": "u8"
          }
        ]
      }
    }
  ]
};
