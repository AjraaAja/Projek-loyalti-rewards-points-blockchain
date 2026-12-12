module.exports = {
  solidity: {
    version: "0.8.28",
    settings: {
      evmVersion: "cancun",
      modelChecker: {
        engine: "chc",
        contracts: { "contracts/rewardspoint.sol": ["LoyaltyRewardToken"] },
        targets: ["assert", "underflow", "overflow", "divByZero", "outOfBounds"],
        timeout: 20000,
      },
    },
  },
};